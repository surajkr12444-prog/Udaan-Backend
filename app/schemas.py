from pydantic import BaseModel, EmailStr, Field, field_validator

class SendOtpRequest(BaseModel):
    mobile: str = Field(min_length=10, max_length=16)
    @field_validator("mobile")
    @classmethod
    def clean_mobile(cls, v: str) -> str:
        digits = "".join(ch for ch in v if ch.isdigit())
        if len(digits) < 10: raise ValueError("Enter a valid mobile number")
        return digits

class VerifyOtpRequest(BaseModel):
    mobile: str = Field(min_length=10, max_length=16)
    otp: str = Field(min_length=4, max_length=8)

class SignupRequest(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)
    first_name: str = Field(min_length=1, max_length=60)
    middle_name: str | None = Field(default=None, max_length=60)
    last_name: str = Field(min_length=1, max_length=60)
    address: str = Field(min_length=5, max_length=300)
    mobile: str = Field(min_length=10, max_length=16)
    occupation_status: str
    job_title: str | None = Field(default=None, max_length=120)
    annual_income: float | None = Field(default=None, ge=0)
    business_name: str | None = Field(default=None, max_length=160)
    business_sector: str | None = None
    business_stage: str | None = None
    business_location: str | None = None
    business_address: str | None = Field(default=None, max_length=250)
    funding_min: float | None = Field(default=None, ge=0)
    funding_max: float | None = Field(default=None, ge=0)
    category: str | None = None
    is_business_owner: bool = False
    skip_business: bool = False

class LoginRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    password: str

class UserResponse(BaseModel):
    id: str
    username: str
    email: EmailStr
    first_name: str | None = None
    last_name: str | None = None
    profile_completion: int
    business_complete: bool

class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class ProfileUpdate(BaseModel):
    first_name: str | None = None
    middle_name: str | None = None
    last_name: str | None = None
    address: str | None = None
    occupation_status: str | None = None
    job_title: str | None = None
    annual_income: float | None = Field(default=None, ge=0)
    business_name: str | None = None
    business_sector: str | None = None
    business_stage: str | None = None
    business_location: str | None = None
    business_address: str | None = None
    funding_min: float | None = Field(default=None, ge=0)
    funding_max: float | None = Field(default=None, ge=0)
    category: str | None = None
    is_business_owner: bool | None = None

class ProfileResponse(BaseModel):
    username: str | None = None
    email: EmailStr | None = None
    first_name: str | None = None
    middle_name: str | None = None
    last_name: str | None = None
    address: str | None = None
    mobile: str | None = None
    mobile_verified: bool = False
    occupation_status: str | None = None
    job_title: str | None = None
    annual_income: float | None = None
    business_name: str | None = None
    business_sector: str | None = None
    business_stage: str | None = None
    business_location: str | None = None
    business_address: str | None = None
    funding_min: float | None = None
    funding_max: float | None = None
    category: str | None = None
    is_business_owner: bool = False
    completion: int

class DashboardResponse(BaseModel):
    profile_completion: int
    matched_schemes: int
    eligible_loans: int
    saved_schemes: int
    best_match_score: int
    business_complete: bool

class RecommendationsResponse(BaseModel):
    scheme_ids: list[str]
