from datetime import datetime

from pydantic import EmailStr
from pydantic import Field

from app.schemas import ApiModel


class UserResponse(ApiModel):
    user_id: str
    username: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime


class UserCreate(ApiModel):
    username: str = Field(min_length=3, max_length=80, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    role: str = Field(pattern=r"^(ADMIN|OPERATOR|VIEWER)$")


class UserUpdate(ApiModel):
    role: str | None = Field(None, pattern=r"^(ADMIN|OPERATOR|VIEWER)$")
    is_active: bool | None = None
    password: str | None = Field(None, min_length=12, max_length=128)
