from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Kind = Literal["warmup", "fast", "easy", "cooldown", "steady"]


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    is_admin: bool
    strava_connected: bool = False


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=60)
    password: str = Field(min_length=6, max_length=72)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class SegmentIn(BaseModel):
    label: str = Field(min_length=1, max_length=60)
    distance_m: float = Field(gt=0, le=200_000)
    kind: Kind = "steady"


class WorkoutIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    segments: list[SegmentIn] = Field(min_length=1, max_length=60)


class WorkoutOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str | None
    segments: list[SegmentIn]
    total_m: float
    created_at: datetime


class RunStart(BaseModel):
    workout_id: int | None = None
    name: str | None = None


class PointIn(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    t: int  # epoch em milissegundos
    acc: float | None = None  # precisao do GPS em metros


class PointsIn(BaseModel):
    points: list[PointIn] = Field(max_length=500)


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    workout_id: int | None
    name: str | None
    status: str
    source: str
    started_at: datetime
    ended_at: datetime | None
    distance_m: float
    duration_s: float
    strava_id: int | None


class RunDetail(RunOut):
    points: list[list[float]]
    workout: WorkoutOut | None = None
