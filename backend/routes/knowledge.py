import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import select, func

from ..database import get_db
from ..models import Subject, Topic, KnowledgeRecord, User
from ..schemas import (
    SubjectCreate, SubjectOut, TopicOut, TopicUpdate, TopicMasteryOut, ErrorOut,
)
from ..deps import get_current_user

router = APIRouter(tags=["knowledge"])


@router.get("/subjects", response_model=List[SubjectOut], responses={401: {"model": ErrorOut}})
def list_subjects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.execute(
        select(Subject)
        .options(joinedload(Subject.topics))
        .where(Subject.user_id == current_user.id)
        .order_by(Subject.created_at.desc())
    ).scalars().unique().all()
    out = []
    for s in rows:
        out.append(SubjectOut(
            id=s.id, user_id=s.user_id, name=s.name, description=s.description,
            color=s.color, icon=s.icon, topics_count=len(s.topics),
            created_at=s.created_at, updated_at=s.updated_at,
        ))
    return out


@router.post(
    "/subjects",
    response_model=SubjectOut,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorOut}, 401: {"model": ErrorOut}},
)
def create_subject(
    payload: SubjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    subject = Subject(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        name=payload.name,
        description=payload.description,
        color=payload.color,
        icon=payload.icon,
    )
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return SubjectOut(
        id=subject.id, user_id=subject.user_id, name=subject.name,
        description=subject.description, color=subject.color, icon=subject.icon,
        topics_count=0, created_at=subject.created_at, updated_at=subject.updated_at,
    )


@router.get("/subjects/{subject_id}/topics", response_model=List[TopicOut], responses={401: {"model": ErrorOut}, 404: {"model": ErrorOut}})
def list_topics(
    subject_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    subject = db.execute(
        select(Subject).where(Subject.id == subject_id, Subject.user_id == current_user.id)
    ).scalars().first()
    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found")
    rows = db.execute(
        select(Topic).where(Topic.subject_id == subject_id).order_by(Topic.order_index.asc())
    ).scalars().all()
    # Attach mastery info if present
    topic_ids = [t.id for t in rows]
    records = {}
    if topic_ids:
        recs = db.execute(
            select(KnowledgeRecord).where(KnowledgeRecord.topic_id.in_(topic_ids))
        ).scalars().all()
        for r in recs:
            records[r.topic_id] = r
    out = []
    for t in rows:
        rec = records.get(t.id)
        out.append(TopicOut(
            id=t.id, subject_id=t.subject_id, name=t.name, description=t.description,
            order_index=t.order_index, estimated_hours=float(t.estimated_hours),
            mastery_level=rec.mastery_level if rec else None,
            confidence_score=float(rec.confidence_score) if rec else None,
            last_studied=rec.last_studied if rec else None,
            next_review=rec.next_review if rec else None,
        ))
    return out


@router.patch(
    "/topics/{topic_id}",
    response_model=TopicMasteryOut,
    responses={400: {"model": ErrorOut}, 401: {"model": ErrorOut}, 404: {"model": ErrorOut}},
)
def update_topic_mastery(
    topic_id: str,
    payload: TopicUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    topic = db.execute(select(Topic).where(Topic.id == topic_id)).scalars().first()
    if topic is None:
        raise HTTPException(status_code=404, detail="Topic not found")
    subject = db.execute(
        select(Subject).where(Subject.id == topic.subject_id, Subject.user_id == current_user.id)
    ).scalars().first()
    if subject is None:
        raise HTTPException(status_code=404, detail="Topic not found")
    record = db.execute(
        select(KnowledgeRecord).where(
            KnowledgeRecord.user_id == current_user.id,
            KnowledgeRecord.topic_id == topic_id,
        )
    ).scalars().first()
    now = datetime.now(timezone.utc)
    if record is None:
        record = KnowledgeRecord(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            topic_id=topic_id,
            mastery_level=payload.mastery_level or "not_started",
            confidence_score=payload.confidence_score or 0.0,
            last_studied=now,
            next_review=now + timedelta(days=7),
            evidence_count=1,
        )
        db.add(record)
    else:
        if payload.mastery_level is not None:
            record.mastery_level = payload.mastery_level
        if payload.confidence_score is not None:
            record.confidence_score = payload.confidence_score
        record.last_studied = now
        record.next_review = now + timedelta(days=7)
        record.evidence_count = (record.evidence_count or 0) + 1
    db.commit()
    db.refresh(record)
    return TopicMasteryOut(
        id=record.id, user_id=record.user_id, topic_id=record.topic_id,
        mastery_level=record.mastery_level, confidence_score=float(record.confidence_score),
        last_studied=record.last_studied, next_review=record.next_review,
        evidence_count=record.evidence_count, created_at=record.created_at, updated_at=record.updated_at,
    )
