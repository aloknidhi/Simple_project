from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field


# ---- Auth ----
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 1800


class UserOut(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    is_active: bool
    is_superuser: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ---- Data sources ----
class SourceCreate(BaseModel):
    source_type: str
    name: str
    settings: Optional[dict] = None


class SourceOut(BaseModel):
    id: str
    user_id: str
    source_type: str
    name: str
    connection_status: str
    last_sync: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SourceDisconnect(BaseModel):
    message: str


# ---- Conversations ----
class ConversationUpload(BaseModel):
    upload_id: str
    status: str
    message: str
    estimated_completion: Optional[datetime] = None


class ConversationOut(BaseModel):
    id: str
    source_id: Optional[str] = None
    title: Optional[str] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    message_count: int = 0
    has_analysis: bool = False


class ConversationList(BaseModel):
    conversations: List[ConversationOut]
    total: int
    limit: int
    offset: int


class MessageOut(BaseModel):
    id: str
    role: str
    content: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetail(BaseModel):
    id: str
    source_id: Optional[str] = None
    title: Optional[str] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    messages: List[MessageOut] = []


class AnalyzeRequest(BaseModel):
    analysis_types: List[str] = ["topic_extraction", "knowledge_assessment"]
    auto_approve: bool = False


class AnalyzeResponse(BaseModel):
    analysis_id: str
    status: str
    analysis_types: List[str]
    created_at: datetime


# ---- Knowledge ----
class SubjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None


class SubjectOut(BaseModel):
    id: str
    user_id: str
    name: str
    description: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None
    topics_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TopicOut(BaseModel):
    id: str
    subject_id: str
    name: str
    description: Optional[str] = None
    order_index: int = 0
    estimated_hours: float = 1.0
    mastery_level: Optional[str] = None
    confidence_score: Optional[float] = None
    last_studied: Optional[datetime] = None
    next_review: Optional[datetime] = None

    model_config = {"from_attributes": True}


class TopicUpdate(BaseModel):
    mastery_level: Optional[str] = None
    confidence_score: Optional[float] = None
    notes: Optional[str] = None


class TopicMasteryOut(BaseModel):
    id: str
    user_id: str
    topic_id: str
    mastery_level: str
    confidence_score: float
    last_studied: Optional[datetime] = None
    next_review: Optional[datetime] = None
    evidence_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ---- Plans ----
class PlanGenerate(BaseModel):
    title: str
    description: Optional[str] = None
    goals: Optional[List[str]] = None
    start_date: date
    end_date: date
    total_hours: Optional[float] = None
    daily_hours: Optional[float] = None
    current_level: Optional[str] = None
    preferred_time: Optional[str] = None


class TaskOut(BaseModel):
    id: str
    plan_id: str
    topic_id: Optional[str] = None
    title: str
    description: Optional[str] = None
    estimated_duration_minutes: int = 60
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    status: str = "pending"
    priority: int = 3

    model_config = {"from_attributes": True}


class PlanOut(BaseModel):
    id: str
    user_id: str
    title: str
    description: Optional[str] = None
    start_date: date
    end_date: date
    total_hours: float = 0.0
    actual_hours: float = 0.0
    status: str = "active"
    created_by: str = "ai"
    tasks: List[TaskOut] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PlanListOut(BaseModel):
    id: str
    user_id: str
    title: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ---- Activities ----
class ActivityStart(BaseModel):
    title: str
    task_id: Optional[str] = None
    subject_id: Optional[str] = None
    topic_id: Optional[str] = None


class ActivityOut(BaseModel):
    id: str
    user_id: str
    task_id: Optional[str] = None
    title: str
    description: Optional[str] = None
    subject_id: Optional[str] = None
    topic_id: Optional[str] = None
    started_at: datetime
    ended_at: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    status: str = "in_progress"
    device_type: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ActivityStop(BaseModel):
    id: str
    user_id: str
    task_id: Optional[str] = None
    title: str
    started_at: datetime
    ended_at: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    status: str = "completed"


# ---- Analytics ----
class DailyAnalytics(BaseModel):
    date: str
    total_study_time_minutes: int = 0
    target_time_minutes: int = 180
    completion_percentage: int = 0
    activities_count: int = 0
    topics_studied: int = 0
    focus_score: float = 0.0


# ---- Errors ----
class ErrorOut(BaseModel):
    detail: str
