from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from ..geo import accumulate
from ..models import Run, Workout
from ..schemas import PointsIn, RunDetail, RunOut, RunStart
from ..security import CurrentUser, DbSession

router = APIRouter(prefix="/runs", tags=["runs"])


def _get(db, user, run_id: int) -> Run:
    r = db.get(Run, run_id)
    if not r or r.user_id != user.id:
        raise HTTPException(404, "Corrida nao encontrada")
    return r


@router.get("", response_model=list[RunOut])
def list_runs(user: CurrentUser, db: DbSession, limit: int = 50):
    q = select(Run).where(Run.user_id == user.id).order_by(Run.started_at.desc()).limit(min(limit, 200))
    return db.scalars(q).all()


@router.post("", response_model=RunOut, status_code=201)
def start_run(data: RunStart, user: CurrentUser, db: DbSession):
    name = data.name
    if data.workout_id is not None:
        w = db.get(Workout, data.workout_id)
        if not w or w.user_id != user.id:
            raise HTTPException(404, "Treino nao encontrado")
        name = name or w.name
    run = Run(user_id=user.id, workout_id=data.workout_id, name=name, source="live")
    db.add(run)
    db.commit()
    return run


@router.get("/{run_id}", response_model=RunDetail)
def get_run(run_id: int, user: CurrentUser, db: DbSession):
    return _get(db, user, run_id)


@router.post("/{run_id}/points", response_model=RunOut)
def add_points(run_id: int, data: PointsIn, user: CurrentUser, db: DbSession):
    run = _get(db, user, run_id)
    if run.status != "active":
        raise HTTPException(409, "Corrida ja finalizada")
    from ..geo import MAX_ACCURACY

    new = [[p.lat, p.lon, p.t] for p in sorted(data.points, key=lambda p: p.t) if p.acc is None or p.acc <= MAX_ACCURACY]
    points, dist = accumulate(run.points or [], new, run.distance_m or 0)
    run.points = points
    run.distance_m = dist
    if len(points) > 1:
        run.duration_s = (points[-1][2] - points[0][2]) / 1000
    db.commit()
    return run


@router.post("/{run_id}/finish", response_model=RunOut)
def finish_run(run_id: int, user: CurrentUser, db: DbSession):
    run = _get(db, user, run_id)
    if run.status == "active":
        run.status = "finished"
        run.ended_at = datetime.now(timezone.utc)
        db.commit()
    return run


@router.delete("/{run_id}", status_code=204)
def delete_run(run_id: int, user: CurrentUser, db: DbSession):
    db.delete(_get(db, user, run_id))
    db.commit()
