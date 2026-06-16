from pydantic import BaseModel, Field, EmailStr, field_validator
from datetime import datetime
from typing import Optional


class TodoCreate(BaseModel):
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    priority: Optional[str] = "medium"
    category: Optional[str] = None
    parent_id: Optional[int] = None
    recurrence_type: Optional[str] = None

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v):
        if v not in ("low", "medium", "high"):
            raise ValueError("priority must be low, medium, or high")
        return v

    @field_validator("recurrence_type")
    @classmethod
    def validate_recurrence(cls, v):
        if v is not None and v not in ("daily", "weekly", "monthly"):
            raise ValueError("recurrence_type must be daily, weekly, or monthly")
        return v


class TodoUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    completed: Optional[bool] = None
    due_date: Optional[datetime] = None
    priority: Optional[str] = None
    category: Optional[str] = None
    parent_id: Optional[int] = None
    recurrence_type: Optional[str] = None

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v):
        if v is not None and v not in ("low", "medium", "high"):
            raise ValueError("priority must be low, medium, or high")
        return v

    @field_validator("recurrence_type")
    @classmethod
    def validate_recurrence(cls, v):
        if v is not None and v not in ("daily", "weekly", "monthly"):
            raise ValueError("recurrence_type must be daily, weekly, or monthly")
        return v


class TodoResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    completed: bool
    due_date: Optional[datetime] = None
    priority: str
    category: Optional[str] = None
    position: int
    parent_id: Optional[int] = None
    recurrence_type: Optional[str] = None
    recurrence_next_date: Optional[datetime] = None
    created_at: datetime
    children: list["TodoResponse"] = []

    model_config = {"from_attributes": True}

    @field_validator("children", mode="before")
    @classmethod
    def default_children(cls, v):
        return v or []


class TodoReorderItem(BaseModel):
    id: int
    position: int


class TodoReorder(BaseModel):
    order: list[TodoReorderItem]


class BatchResponse(BaseModel):
    updated_count: int = 0
    deleted_count: int = 0


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    security_question: Optional[str] = Field(None, max_length=255)
    security_answer: Optional[str] = Field(None, max_length=255)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    email: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(..., min_length=6, max_length=128)


class ForgotPasswordQuestionRequest(BaseModel):
    email: EmailStr


class ForgotPasswordQuestionResponse(BaseModel):
    email: str
    security_question: str


class ForgotPasswordResetRequest(BaseModel):
    email: EmailStr
    security_answer: str
    new_password: str = Field(..., min_length=6, max_length=128)
