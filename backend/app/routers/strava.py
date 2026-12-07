import time
from datetime import datetime, timezone
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy import select

from ..config import settings
from ..fileio import to_gpx
from ..models import Run, User
from ..security import CurrentUser, DbSession, make_token, read_token

router = APIRouter(prefix="/strava", tags=["strava"])

AUTH_URL = "https://www.strava.com/oauth/authorize"
TOKEN_URL = "https://www.strava.com/oauth/token"
API = "https://www.strava.com/api/v3"
RUN_TYPES = {"Run", "TrailRun", "VirtualRun"}


def _require_config() -> None:
    if not settings.strava_client_id or not settings.strava_client_secret:
        raise HTTPException(503, "Strava nao configurado: defina STRAVA_CLIENT_ID e STRAVA_CLIENT_SECRET")


def _redirect_uri() -> str:
    return f"{settings.public_url.rstrip('/')}/api/strava/callback"


def _store_tokens(user: User, data: dict) -> None:
    user.strava_access_token = data["access_token"]
    user.strava_refresh_token = data["refresh_token"]
    user.strava_expires_at = data["expires_at"]
    athlete = data.get("athlete")
    if athlete and athlete.get("id"):
        user.strava_athlete_id = athlete["id"]


def _access_token(user: User, db) -> str:
    if not user.strava_refresh_token:
        raise HTTPException(409, "Conecte sua conta do Strava primeiro")
    if (user.strava_expires_at or 0) - 60 < time.time():
        r = httpx.post(
            TOKEN_URL,
            data={
                "client_id": settings.strava_client_id,
                "client_secret": settings.strava_client_secret,
                "grant_type": "refresh_token",
                "refresh_token": user.strava_refresh_token,
            },
            timeout=20,
        )
        if r.status_code != 200:
            raise HTTPException(502, "O Strava recusou renovar o acesso. Conecte de novo")
        _store_tokens(user, r.json())
        db.commit()
    return user.strava_access_token or ""


@router.get("/auth-url")
def auth_url(user: CurrentUser):
    _require_config()
    state = make_token(str(user.id), minutes=15, kind="strava_state")
    query = urlencode(
        {
            "client_id": settings.strava_client_id,
            "redirect_uri": _redirect_uri(),
            "response_type": "code",
            "approval_prompt": "auto",
            "scope": "read,activity:read_all,activity:write",
            "state": state,
        }
    )
    return {"url": f"{AUTH_URL}?{query}"}


@router.get("/callback", include_in_schema=False)
def callback(db: DbSession, code: str = "", state: str = "", error: str = ""):
    back = settings.public_url.rstrip("/") + "/settings"
    sub = read_token(state, kind="strava_state")
    user = db.get(User, int(sub)) if sub and sub.isdigit() else None
    if error or not code or not user:
        return RedirectResponse(f"{back}?strava=erro")
    _require_config()
    r = httpx.post(
        TOKEN_URL,
        data={
            "client_id": settings.strava_client_id,
            "client_secret": settings.strava_client_secret,
            "code": code,
            "grant_type": "authorization_code",
        },
        timeout=20,
    )
    if r.status_code != 200:
        return RedirectResponse(f"{back}?strava=erro")
    _store_tokens(user, r.json())
    db.commit()
    return RedirectResponse(f"{back}?strava=ok")


@router.delete("/disconnect", status_code=204)
def disconnect(user: CurrentUser, db: DbSession):
    user.strava_access_token = user.strava_refresh_token = None
    user.strava_expires_at = user.strava_athlete_id = None
    db.commit()


def _fetch_points(token: str, activity_id: int) -> list[list[float]]:
    r = httpx.get(
        f"{API}/activities/{activity_id}/streams",
        params={"keys": "latlng,time", "key_by_type": "true"},
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    if r.status_code != 200:
        return []
    data = r.json()
    latlng = (data.get("latlng") or {}).get("data") or []
    times = (data.get("time") or {}).get("data") or []
    return [[ll[0], ll[1], float(times[i]) * 1000] for i, ll in enumerate(latlng) if i < len(times)]


@router.post("/sync")
def sync(user: CurrentUser, db: DbSession, limit: int = 30):
    """Importa as corridas mais recentes do Strava que ainda nao estao aqui."""
    _require_config()
    token = _access_token(user, db)
    r = httpx.get(
        f"{API}/athlete/activities",
        params={"per_page": min(max(limit, 1), 60)},
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    if r.status_code != 200:
        raise HTTPException(502, "O Strava nao devolveu as atividades")
    known = set(db.scalars(select(Run.strava_id).where(Run.user_id == user.id, Run.strava_id.is_not(None))).all())
    created = 0
    for act in r.json():
        if act.get("type") not in RUN_TYPES or act["id"] in known:
            continue
        started = datetime.fromisoformat(act["start_date"].replace("Z", "+00:00"))
        start_ms = started.timestamp() * 1000
        points = [[p[0], p[1], start_ms + p[2]] for p in _fetch_points(token, act["id"])]
        db.add(
            Run(
                user_id=user.id,
                name=act.get("name"),
                status="finished",
                source="strava",
                started_at=started,
                ended_at=datetime.fromtimestamp(started.timestamp() + act.get("elapsed_time", 0), tz=timezone.utc),
                distance_m=float(act.get("distance", 0)),
                duration_s=float(act.get("moving_time", 0)),
                strava_id=act["id"],
                points=points,
            )
        )
        created += 1
    db.commit()
    return {"imported": created}


@router.post("/upload/{run_id}")
def upload(run_id: int, user: CurrentUser, db: DbSession):
    """Envia uma corrida finalizada daqui para o Strava como atividade (arquivo GPX)."""
    _require_config()
    run = db.get(Run, run_id)
    if not run or run.user_id != user.id:
        raise HTTPException(404, "Corrida nao encontrada")
    if run.strava_id:
        raise HTTPException(409, "Esta corrida ja esta no Strava")
    if run.status != "finished" or len(run.points or []) < 2:
        raise HTTPException(400, "A corrida precisa estar finalizada e ter pontos de GPS")
    token = _access_token(user, db)
    gpx = to_gpx(run.name or "run-quest", run.points)
    r = httpx.post(
        f"{API}/uploads",
        headers={"Authorization": f"Bearer {token}"},
        data={"data_type": "gpx", "name": run.name or "Corrida", "sport_type": "Run"},
        files={"file": ("run.gpx", gpx, "application/gpx+xml")},
        timeout=60,
    )
    if r.status_code not in (200, 201):
        raise HTTPException(502, "O Strava recusou o envio")
    return {"upload_id": r.json().get("id"), "status": r.json().get("status")}
