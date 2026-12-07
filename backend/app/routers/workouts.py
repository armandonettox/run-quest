from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from ..models import Workout
from ..schemas import WorkoutIn, WorkoutOut
from ..security import CurrentUser, DbSession

router = APIRouter(prefix="/workouts", tags=["workouts"])


def _get(db, user, workout_id: int) -> Workout:
    w = db.get(Workout, workout_id)
    if not w or w.user_id != user.id:
        raise HTTPException(404, "Treino nao encontrado")
    return w


@router.get("", response_model=list[WorkoutOut])
def list_workouts(user: CurrentUser, db: DbSession):
    return db.scalars(select(Workout).where(Workout.user_id == user.id).order_by(Workout.created_at.desc())).all()


@router.post("", response_model=WorkoutOut, status_code=201)
def create_workout(data: WorkoutIn, user: CurrentUser, db: DbSession):
    segs = [s.model_dump() for s in data.segments]
    w = Workout(user_id=user.id, name=data.name, description=data.description, segments=segs, total_m=sum(s["distance_m"] for s in segs))
    db.add(w)
    db.commit()
    return w


@router.get("/{workout_id}", response_model=WorkoutOut)
def get_workout(workout_id: int, user: CurrentUser, db: DbSession):
    return _get(db, user, workout_id)


@router.put("/{workout_id}", response_model=WorkoutOut)
def update_workout(workout_id: int, data: WorkoutIn, user: CurrentUser, db: DbSession):
    w = _get(db, user, workout_id)
    segs = [s.model_dump() for s in data.segments]
    w.name, w.description, w.segments = data.name, data.description, segs
    w.total_m = sum(s["distance_m"] for s in segs)
    db.commit()
    return w


@router.delete("/{workout_id}", status_code=204)
def delete_workout(workout_id: int, user: CurrentUser, db: DbSession):
    w = _get(db, user, workout_id)
    db.delete(w)
    db.commit()
