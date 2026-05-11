from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str = Field(min_length=8, max_length=100)
    email: EmailStr
    role: str
    studentId: int | None = None


class RefreshRequest(BaseModel):
    refreshToken: str


class LogoutRequest(BaseModel):
    refreshToken: str


class AuthResponseDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    token: str
    accessToken: str
    refreshToken: str
    tokenType: str = "Bearer"
    issuedAt: datetime
    expiresAt: datetime
    userId: int | None = None
    username: str | None = None
    email: str | None = None
    role: str | None = None
    studentId: int | None = None
    dashboard: dict[str, Any] | None = None
