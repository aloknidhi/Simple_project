import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from ..database import get_db
from ..models import Activity, Task, User
from ..schemas import ActivityStart, ActivityOut, ActivityStop, ErrorOut
from ..deps import get_current_user

router = APIRouter(tags=["activities"])


@router.post(
    "/start",
    response_model=ActivityOut,
    status_code=status.HTTP_201_CREATED,
    responses={404: {"model": ErrorOut}, 401: {"model": ErrorOut}},
)
def start_activity(
    payload: ActivityStart,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    now = datetime.now(timezone.utc)
    activity = Activity(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        task_id=payload.task_id,
        title=payload.title,
        subject_id=payload.subject_id,
        topic_id=payload.topic_id,
        started_at=now,
        status="in_progress",
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)
    return ActivityOut(
        id=activity.id, user_id=activity.user_id, task_id=activity.task_id, title=activity.title,
        description=activity.description, subject_id=activity.subject_id, topic_id=activity.topic_id,
        started_at=activity.started_at, ended_at=activity.ended_at, duration_minutes=activity.duration_minutes,
        status=activity.status, device_type=activity.device_type, created_at=activity.created_at,
    )


@router.post(
    "/{activity_id}/stop",
    response_model=ActivityStop,
    responses={404: {"model": ErrorOut}, 401: {"model": ErrorOut}},
)
def stop_activity(
    activity_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    activity = db.execute(
        select(Activity).where(Activity.id == activity_id, Activity.user_id == current_user.id)
    ).scalars().first()
    if activity is None:
        raise HTTPException(status_code=404, detail="Activity not found")
    if activity.status != "in_progress":
        raise HTTPException(status_code=400, detail="Activity is not in progress")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    activity.ended_at = now
    if activity.started_at:
        delta = now - activity.started_at
        activity.duration_minutes = int(delta.total_seconds() // 60)
    activity.status = "completed"
    db.commit()
    db.refresh(activity)
    return ActivityStop(
        id=activity.id, user_id=activity.user_id, task_id=activity.task_id, title=activity.title,
        started_at=activity.started_at, ended_at=activity.ended_at,
        duration_minutes=activity.duration_minutes, status=activity.status,
    )
