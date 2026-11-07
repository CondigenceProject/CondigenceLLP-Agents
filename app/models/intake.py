from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


class IntakeStatus(str, Enum):
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    IN_PROGRESS = "IN_PROGRESS"
    CONVERTED_TO_PROJECT = "CONVERTED_TO_PROJECT"


class IntakeCreateRequest(BaseModel):
    requirement: str
    timeline_weeks: Optional[int] = Field(default=3, ge=1, le=52)
    budget_indicative: Optional[float] = None
    notes: Optional[str] = None


class IntakeInDB(BaseModel):
    id: str = Field(alias="_id")
    customer_id: Optional[str] = None
    org_id: Optional[str] = None
    name: str
    email: EmailStr
    company: str
    requirement: str
    timeline_weeks: int = 3
    budget_indicative: Optional[float] = None
    notes: Optional[str] = None
    status: IntakeStatus = IntakeStatus.PENDING_REVIEW
    admin_notes: Optional[str] = None
    is_unverified_sender: bool = False
    task_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        populate_by_name = True


class IntakePublic(BaseModel):
    id: str
    customer_id: Optional[str] = None
    org_id: Optional[str] = None
    name: str
    email: str
    company: str
    requirement: str
    timeline_weeks: int
    status: IntakeStatus
    task_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

