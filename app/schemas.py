from pydantic import BaseModel, EmailStr, Field


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    name: str
    email: EmailStr


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ProfileUpdate(BaseModel):
    categories: list[str] | None = None
    stage: str | None = None
    sector: str | None = None
    location: str | None = None
    funding_min: float | None = None
    funding_max: float | None = None
    business_name: str | None = Field(default=None, max_length=180)


class ProfileResponse(BaseModel):
    categories: list[str] | None = None
    stage: str | None = None
    sector: str | None = None
    location: str | None = None
    funding_min: float | None = None
    funding_max: float | None = None
    business_name: str | None = None
    completion: int
