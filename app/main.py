import json
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session
from .config import settings
from .database import Base, engine, get_db
from .models import Profile, User
from .schemas import AuthResponse, LoginRequest, ProfileResponse, ProfileUpdate, SignupRequest, UserResponse
from .security import create_access_token, get_current_user, hash_password, verify_password

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Udaan.AI Backend", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def user_out(user: User) -> UserResponse:
    return UserResponse(id=user.id, name=user.name, email=user.email)


def completion(profile: Profile | None) -> int:
    if not profile:
        return 0
    answered = 0
    if profile.categories and len(json.loads(profile.categories)) > 0:
        answered += 1
    if profile.stage:
        answered += 1
    if profile.sector:
        answered += 1
    if profile.location:
        answered += 1
    if profile.funding_min is not None and profile.funding_max is not None:
        answered += 1
    return answered * 20


def profile_out(profile: Profile | None) -> ProfileResponse:
    if not profile:
        return ProfileResponse(completion=0)
    return ProfileResponse(
        categories=json.loads(profile.categories) if profile.categories else None,
        stage=profile.stage,
        sector=profile.sector,
        location=profile.location,
        funding_min=profile.funding_min,
        funding_max=profile.funding_max,
        business_name=profile.business_name,
        completion=completion(profile),
    )


@app.get("/")
def root():
    return {"service": "Udaan.AI Backend", "status": "ok"}


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/auth/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return AuthResponse(access_token=create_access_token(user.id), user=user_out(user))


@app.post("/api/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower().strip()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return AuthResponse(access_token=create_access_token(user.id), user=user_out(user))


@app.get("/api/auth/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return user_out(user)


@app.get("/api/profile", response_model=ProfileResponse)
def get_profile(user: User = Depends(get_current_user)):
    return profile_out(user.profile)


@app.put("/api/profile", response_model=ProfileResponse)
def update_profile(payload: ProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = user.profile or Profile(user_id=user.id)
    incoming = payload.model_dump(exclude_unset=True)

    if "categories" in incoming:
        profile.categories = json.dumps(incoming["categories"] or [])
    for key in ("stage", "sector", "location", "funding_min", "funding_max", "business_name"):
        if key in incoming:
            setattr(profile, key, incoming[key])

    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile_out(profile)
