import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from ..database import get_db
from ..models import DataSource, User
from ..schemas import SourceCreate, SourceOut, SourceDisconnect, ErrorOut
from ..deps import get_current_user

router = APIRouter(tags=["sources"])


@router.post(
    "",
    response_model=SourceOut,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorOut}, 409: {"model": ErrorOut}},
)
def create_source(
    payload: SourceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = db.execute(
        select(DataSource).where(
            DataSource.user_id == current_user.id,
            DataSource.source_type == payload.source_type,
            DataSource.name == payload.name,
        )
    ).scalars().first()
    if existing:
        raise HTTPException(status_code=409, detail="Source already exists")
    source = DataSource(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        source_type=payload.source_type,
        name=payload.name,
        connection_status="pending",
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


@router.get("", response_model=List[SourceOut], responses={401: {"model": ErrorOut}})
def list_sources(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.execute(
        select(DataSource).where(DataSource.user_id == current_user.id).order_by(DataSource.created_at.desc())
    ).scalars().all()
    return rows


@router.delete(
    "/{source_id}",
    response_model=SourceDisconnect,
    responses={401: {"model": ErrorOut}, 404: {"model": ErrorOut}},
)
def disconnect_source(
    source_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    source = db.execute(
        select(DataSource).where(DataSource.id == source_id, DataSource.user_id == current_user.id)
    ).scalars().first()
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found")
    db.delete(source)
    db.commit()
    return {"message": "Source disconnected successfully"}
