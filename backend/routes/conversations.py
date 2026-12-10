import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from ..database import get_db
from ..models import Conversation, Message, DataSource, User
from ..schemas import (
    ConversationUpload, ConversationOut, ConversationList, ConversationDetail,
    MessageOut, AnalyzeRequest, AnalyzeResponse, ErrorOut,
)
from ..deps import get_current_user

router = APIRouter(tags=["conversations"])


@router.post(
    "/upload",
    response_model=ConversationUpload,
    status_code=status.HTTP_202_ACCEPTED,
    responses={400: {"model": ErrorOut}, 401: {"model": ErrorOut}},
)
def upload_conversation(
    file: UploadFile = File(...),
    source_id: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if file.filename is None or not file.filename.lower().endswith((".zip", ".json")):
        raise HTTPException(status_code=400, detail="Invalid file format")
    # Resolve/default source
    source = None
    if source_id:
        source = db.execute(
            select(DataSource).where(DataSource.id == source_id, DataSource.user_id == current_user.id)
        ).scalars().first()
        if source is None:
            raise HTTPException(status_code=404, detail="Source not found")
    else:
        source = db.execute(
            select(DataSource).where(DataSource.user_id == current_user.id).order_by(DataSource.created_at.desc())
        ).scalars().first()
    upload_id = str(uuid.uuid4())
    # In a full implementation the ZIP would be parsed here and rows inserted.
    # The endpoint accepts the file and returns an upload id for downstream processing.
    return ConversationUpload(
        upload_id=upload_id,
        status="processing",
        message="File received, processing started",
        estimated_completion=datetime.now(timezone.utc) + timedelta(minutes=5),
    )


@router.get("", response_model=ConversationList, responses={401: {"model": ErrorOut}})
def list_conversations(
    source_id: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Conversation).where(Conversation.user_id == current_user.id)
    if source_id:
        query = query.where(Conversation.source_id == source_id)
    total = db.execute(select(func.count()).select_from(query.subquery())).scalar() or 0
    rows = db.execute(query.order_by(Conversation.created_at.desc()).offset(offset).limit(limit)).scalars().all()
    items = [
        ConversationOut(
            id=r.id,
            source_id=r.source_id,
            title=r.title,
            started_at=r.started_at,
            ended_at=r.ended_at,
            message_count=len(r.messages),
            has_analysis=False,
        )
        for r in rows
    ]
    return ConversationList(conversations=items, total=total, limit=limit, offset=offset)


@router.get("/{conversation_id}", response_model=ConversationDetail, responses={401: {"model": ErrorOut}, 404: {"model": ErrorOut}})
def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conv = db.execute(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
    ).scalars().first()
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return ConversationDetail(
        id=conv.id,
        source_id=conv.source_id,
        title=conv.title,
        started_at=conv.started_at,
        ended_at=conv.ended_at,
        messages=[
            MessageOut(id=m.id, role=m.role, content=m.content, created_at=m.created_at)
            for m in conv.messages
        ],
    )


@router.post(
    "/{conversation_id}/analyze",
    response_model=AnalyzeResponse,
    responses={401: {"model": ErrorOut}, 404: {"model": ErrorOut}},
)
def analyze_conversation(
    conversation_id: str,
    payload: AnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conv = db.execute(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
    ).scalars().first()
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return AnalyzeResponse(
        analysis_id=str(uuid.uuid4()),
        status="pending",
        analysis_types=payload.analysis_types,
        created_at=datetime.now(timezone.utc),
    )
