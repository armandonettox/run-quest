from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select

from ..config import settings
from ..models import User
from ..schemas import Credentials, TokenOut, UserOut
from ..security import CurrentUser, DbSession, check_password, hash_password, make_token

router = APIRouter(prefix="/auth", tags=["auth"])


def to_out(user: User) -> UserOut:
    return UserOut(id=user.id, username=user.username, is_admin=user.is_admin, strava_connected=bool(user.strava_refresh_token))


@router.get("/status")
def registration_status(db: DbSession):
    """Diz ao front se ja existe usuario e se o cadastro esta aberto."""
    count = db.scalar(select(func.count()).select_from(User)) or 0
    return {"has_users": count > 0, "registration_open": count == 0 or settings.allow_registration}


@router.post("/register", response_model=TokenOut, status_code=201)
def register(data: Credentials, db: DbSession):
    count = db.scalar(select(func.count()).select_from(User)) or 0
    if count > 0 and not settings.allow_registration:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Cadastro fechado neste servidor")
    username = data.username.strip().lower()
    if db.scalar(select(User).where(User.username == username)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Usuario ja existe")
    user = User(username=username, password_hash=hash_password(data.password), is_admin=count == 0)
    db.add(user)
    db.commit()
    return TokenOut(access_token=make_token(str(user.id)))


@router.post("/login", response_model=TokenOut)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    user = db.scalar(select(User).where(User.username == form.username.strip().lower()))
    if not user or not check_password(form.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Usuario ou senha incorretos")
    return TokenOut(access_token=make_token(str(user.id)))


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return to_out(user)
