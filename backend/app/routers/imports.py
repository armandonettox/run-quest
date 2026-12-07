from datetime import datetime, timezone

from fastapi import APIRouter, File, HTTPException, UploadFile

from ..fileio import parse_fit, parse_gpx
from ..geo import accumulate
from ..models import Run
from ..schemas import RunOut
from ..security import CurrentUser, DbSession

router = APIRouter(prefix="/import", tags=["import"])
MAX_BYTES = 20 * 1024 * 1024


@router.post("/file", response_model=RunOut, status_code=201)
async def import_file(user: CurrentUser, db: DbSession, file: UploadFile = File(...)):
    name = (file.filename or "").lower()
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Arquivo maior que 20 MB")
    try:
        if name.endswith(".gpx"):
            raw = parse_gpx(data)
        elif name.endswith(".fit"):
            raw = parse_fit(data)
        else:
            raise HTTPException(400, "Formato nao suportado. Envie .gpx ou .fit")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "Nao foi possivel ler o arquivo")

    raw.sort(key=lambda p: p[2])
    points, dist = accumulate([], raw, 0.0)
    if len(points) < 2:
        raise HTTPException(400, "O arquivo nao tem pontos de GPS com horario")

    run = Run(
        user_id=user.id,
        name=(file.filename or "Importado").rsplit(".", 1)[0][:150],
        status="finished",
        source="file",
        started_at=datetime.fromtimestamp(points[0][2] / 1000, tz=timezone.utc),
        ended_at=datetime.fromtimestamp(points[-1][2] / 1000, tz=timezone.utc),
        distance_m=dist,
        duration_s=(points[-1][2] - points[0][2]) / 1000,
        points=points,
    )
    db.add(run)
    db.commit()
    return run
