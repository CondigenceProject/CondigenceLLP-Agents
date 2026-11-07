import re
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


class UserRole(str, Enum):
    OWNER = "OWNER"
    ADMIN = "ADMIN"
    CUSTOMER = "CUSTOMER"


class UserStatus(str, Enum):
    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"


class UserInDB(BaseModel):
    id: str = Field(alias="_id")
    email: str
    email_domain: str
    password_hash: str
    role: UserRole
    status: UserStatus
    org_id: Optional[str] = None
    full_name: str
    phone: Optional[str] = None
    failed_logins: int = 0
    locked_until: Optional[datetime] = None
    created_at: datetime
    last_login_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None
    created_by: Optional[str] = None
    token_version: int = 1
    approval_limits: Optional[Dict[str, Any]] = None

    class Config:
        populate_by_name = True


class UserPublic(BaseModel):
    id: str
    email: str
    email_domain: str
    role: UserRole
    status: UserStatus
    org_id: Optional[str] = None
    full_name: str
    phone: Optional[str] = None
    created_at: datetime
    last_login_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None
    approval_limits: Optional[Dict[str, Any]] = None


class UserSignupRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    company: str
    phone: Optional[str] = None
    honeypot: Optional[str] = Field(default="", description="Anti-abuse honeypot; must remain empty")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("password")
    @classmethod
    def validate_password_length(cls, v: str) -> str:
        if len(v) < 12:
            raise ValueError("Password must be at least 12 characters long.")
        return v


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 900
    refresh_token: str
    user: UserPublic


class RefreshTokenRequest(BaseModel):
    refresh_token: Optional[str] = None


class VerifyEmailRequest(BaseModel):
    token: str


class ResendVerificationRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class ForgotPasswordRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password_length(cls, v: str) -> str:
        if len(v) < 12:
            raise ValueError("Password must be at least 12 characters long.")
        return v


class InviteRequest(BaseModel):
    email: EmailStr
    role: UserRole = UserRole.ADMIN
    approval_limits: Optional[Dict[str, Any]] = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class AcceptInviteRequest(BaseModel):
    token: str
    password: str
    full_name: str

    @field_validator("password")
    @classmethod
    def validate_invite_password(cls, v: str) -> str:
        if len(v) < 12:
            raise ValueError("Password must be at least 12 characters long.")
        return v


class UpdateUserAdminRequest(BaseModel):
    role: Optional[UserRole] = None
    status: Optional[UserStatus] = None
    approval_limits: Optional[Dict[str, Any]] = None
    full_name: Optional[str] = None
