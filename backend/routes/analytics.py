from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from ..database import get_db
from ..models import Activity, User
from ..schemas import DailyAnalytics, ErrorOut
from ..deps import get_current_user

router = APIRouter(tags=["analytics"])


@router.get(
    "/daily",
    response_model=DailyAnalytics,
    responses={401: {"model": ErrorOut}},
)
def daily_analytics(
    for_date: date | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    target = for_date or date.today()
    start = datetime.combine(target, datetime.min.time()).replace(tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    activities = db.execute(
        select(Activity).where(
            Activity.user_id == current_user.id,
            Activity.started_at >= start,
            Activity.started_at < end,
        )
    ).scalars().all()
    total_minutes = sum((a.duration_minutes or 0) for a in activities)
    topics_studied = len({a.topic_id for a in activities if a.topic_id})
    target_minutes = 180
    completion = int((total_minutes / target_minutes) * 100) if total_minutes else 0
    focus_score = round(min(total_minutes / target_minutes, 1.0), 2)
    return DailyAnalytics(
        date=target.isoformat(),
        total_study_time_minutes=total_minutes,
        target_time_minutes=target_minutes,
        completion_percentage=min(completion, 100),
        activities_count=len(activities),
        topics_studied=topics_studied,
        focus_score=focus_score,
    )
