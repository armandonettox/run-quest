from datetime import datetime, timedelta, timezone
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import User

oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt()).decode()


def check_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode()[:72], hashed.encode())
    except ValueError:
        return False


def make_token(subject: str, minutes: int | None = None, kind: str = "access") -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=minutes or settings.token_expire_minutes)
    return jwt.encode({"sub": subject, "exp": exp, "kind": kind}, settings.secret_key, algorithm=ALGORITHM)


def read_token(token: str, kind: str = "access") -> str | None:
    try:
        data = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
    if data.get("kind") != kind:
        return None
    return data.get("sub")


def current_user(token: Annotated[str, Depends(oauth2)], db: Annotated[Session, Depends(get_db)]) -> User:
    sub = read_token(token)
    user = db.get(User, int(sub)) if sub and sub.isdigit() else None
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sessao invalida", headers={"WWW-Authenticate": "Bearer"})
    return user


CurrentUser = Annotated[User, Depends(current_user)]
DbSession = Annotated[Session, Depends(get_db)]
