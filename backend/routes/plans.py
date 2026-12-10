import uuid
from datetime import date, datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from ..database import get_db
from ..models import Plan, Task, Topic, User
from ..schemas import PlanGenerate, PlanOut, PlanListOut, TaskOut, ErrorOut
from ..deps import get_current_user

router = APIRouter(tags=["plans"])


@router.post(
    "/generate",
    response_model=PlanOut,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorOut}, 401: {"model": ErrorOut}},
)
def generate_plan(
    payload: PlanGenerate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="end_date must be after start_date")
    total_hours = payload.total_hours or ((payload.end_date - payload.start_date).days + 1) * (payload.daily_hours or 2.0)
    plan = Plan(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        title=payload.title,
        description=payload.description,
        start_date=payload.start_date,
        end_date=payload.end_date,
        total_hours=float(total_hours),
        status="active",
        created_by="ai",
    )
    db.add(plan)
    db.flush()  # get plan.id before tasks
    # Build a simple ordered task list from the user's topics
    topics = db.execute(select(Topic).order_by(Topic.created_at.asc())).scalars().all()
    days = (payload.end_date - payload.start_date).days + 1
    hours_per_day = float(total_hours) / max(days, 1)
    task_idx = 0
    for day in range(days):
        if not topics:
            break
        topic = topics[task_idx % len(topics)]
        scheduled_start = datetime.combine(payload.start_date + timedelta(days=day), datetime.min.time())
        task = Task(
            id=str(uuid.uuid4()),
            plan_id=plan.id,
            topic_id=topic.id,
            title=f"Study {topic.name}",
            description=f"Review {topic.name} for day {day + 1} of the plan",
            estimated_duration_minutes=int(hours_per_day * 60),
            scheduled_start=scheduled_start,
            scheduled_end=scheduled_start + timedelta(hours=hours_per_day),
            status="pending",
            priority=3,
        )
        db.add(task)
        task_idx += 1
    db.commit()
    db.refresh(plan)
    task_rows = db.execute(select(Task).where(Task.plan_id == plan.id)).scalars().all()
    return PlanOut(
        id=plan.id, user_id=plan.user_id, title=plan.title, description=plan.description,
        start_date=plan.start_date, end_date=plan.end_date, total_hours=float(plan.total_hours),
        actual_hours=0.0, status=plan.status, created_by=plan.created_by,
        tasks=[TaskOut(
            id=t.id, plan_id=t.plan_id, topic_id=t.topic_id, title=t.title,
            description=t.description, estimated_duration_minutes=t.estimated_duration_minutes,
            scheduled_start=t.scheduled_start, scheduled_end=t.scheduled_end,
            status=t.status, priority=t.priority,
        ) for t in task_rows],
        created_at=plan.created_at, updated_at=plan.updated_at,
    )


@router.get("", response_model=List[PlanListOut], responses={401: {"model": ErrorOut}})
def list_plans(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.execute(
        select(Plan).where(Plan.user_id == current_user.id).order_by(Plan.created_at.desc())
    ).scalars().all()
    return [PlanListOut(id=r.id, user_id=r.user_id, title=r.title, status=r.status, created_at=r.created_at) for r in rows]
