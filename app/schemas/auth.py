
from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
)


# Registration request
class UserRegister(BaseModel):

    full_name: str = Field(
        min_length=2,
        max_length=150
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128
    )


# User response
class UserResponse(BaseModel):

    id: UUID
    full_name: str
    email: EmailStr
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


# Login request
class LoginRequest(BaseModel):

    email: EmailStr
    password: str = Field(
        min_length=1,
        max_length=128
    )


# Token response
class TokenResponse(BaseModel):

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


# Refresh request
class RefreshRequest(BaseModel):

    refresh_token: str = Field(min_length=1)


# Logout request
class LogoutRequest(BaseModel):

    refresh_token: str = Field(min_length=1)
