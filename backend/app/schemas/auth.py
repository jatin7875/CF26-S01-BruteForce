from pydantic import Field

from app.schemas import ApiModel
from app.schemas.user import UserResponse


class LoginRequest(ApiModel):
    username: str = Field(min_length=3)
    password: str = Field(min_length=8)


class TokenResponse(ApiModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
