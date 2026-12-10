from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from ..database import get_db
from ..models import User
from ..schemas import UserRegister, UserLogin, Token, UserOut, ErrorOut
from ..auth import hash_password, verify_password, create_access_token
from ..deps import get_current_user

router = APIRouter(tags=["auth"])


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorOut}, 409: {"model": ErrorOut}},
)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    existing = db.execute(select(User).where(User.email == payload.email)).scalars().first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post(
    "/login",
    response_model=Token,
    responses={401: {"model": ErrorOut}},
)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.email == payload.email)).scalars().first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access_token = create_access_token(data={"sub": user.id})
    return Token(access_token=access_token, expires_in=1800)


@router.post("/logout", response_model=dict)
def logout():
    # Stateless JWT: nothing to invalidate server-side. Client discards the token.
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserOut, responses={401: {"model": ErrorOut}})
def me(current_user: User = Depends(get_current_user)):
    return current_user
