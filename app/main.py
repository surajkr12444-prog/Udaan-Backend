from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import DuplicateKeyError, PyMongoError

from .config import settings
from .database import client, ensure_indexes, ping_database, profiles, users
from .schemas import (
    AuthResponse,
    LoginRequest,
    ProfileResponse,
    ProfileUpdate,
    SignupRequest,
    UserResponse,
)
from .security import create_access_token, get_current_user, hash_password, verify_password


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        ensure_indexes()
        print(f"Connected to MongoDB database: {settings.mongodb_db}")
    except PyMongoError as exc:
        # Keep the app online so /api/health can report a database problem clearly.
        print(f"MongoDB startup warning: {exc}")
    yield
    client.close()


app = FastAPI(title="Udaan Backend", version="2.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def user_out(user: dict) -> UserResponse:
    return UserResponse(
        id=str(user["_id"]),
        name=user["name"],
        email=user["email"],
    )


def completion(profile: dict | None) -> int:
    if not profile:
        return 0

    answered = 0
    if profile.get("categories"):
        answered += 1
    if profile.get("stage"):
        answered += 1
    if profile.get("sector"):
        answered += 1
    if profile.get("location"):
        answered += 1
    if profile.get("funding_min") is not None and profile.get("funding_max") is not None:
        answered += 1
    return answered * 20


def profile_out(profile: dict | None) -> ProfileResponse:
    if not profile:
        return ProfileResponse(completion=0)

    return ProfileResponse(
        categories=profile.get("categories"),
        stage=profile.get("stage"),
        sector=profile.get("sector"),
        location=profile.get("location"),
        funding_min=profile.get("funding_min"),
        funding_max=profile.get("funding_max"),
        business_name=profile.get("business_name"),
        completion=completion(profile),
    )


@app.get("/")
def root():
    return {
        "service": "Udaan Backend",
        "status": "ok",
        "database": "MongoDB",
    }


@app.get("/api/health")
def health():
    try:
        ping_database()
        return {
            "status": "ok",
            "database": "mongodb",
            "database_name": settings.mongodb_db,
        }
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"MongoDB unavailable: {exc}",
        )


@app.post(
    "/api/auth/signup",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def signup(payload: SignupRequest):
    email = payload.email.lower().strip()

    if users.find_one({"email": email}, {"_id": 1}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user = {
        "name": payload.name.strip(),
        "email": email,
        "password_hash": hash_password(payload.password),
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database error: {exc}",
        )

    user["_id"] = result.inserted_id
    return AuthResponse(
        access_token=create_access_token(result.inserted_id),
        user=user_out(user),
    )


@app.post("/api/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest):
    email = payload.email.lower().strip()

    try:
        user = users.find_one({"email": email})
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database error: {exc}",
        )

    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    return AuthResponse(
        access_token=create_access_token(user["_id"]),
        user=user_out(user),
    )


@app.get("/api/auth/me", response_model=UserResponse)
def me(user: dict = Depends(get_current_user)):
    return user_out(user)


@app.get("/api/profile", response_model=ProfileResponse)
def get_profile(user: dict = Depends(get_current_user)):
    try:
        profile = profiles.find_one({"user_id": user["_id"]})
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database error: {exc}",
        )
    return profile_out(profile)


@app.put("/api/profile", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdate,
    user: dict = Depends(get_current_user),
):
    incoming = payload.model_dump(exclude_unset=True)
    update_fields = dict(incoming)
    update_fields["updated_at"] = datetime.now(timezone.utc)

    try:
        profiles.update_one(
            {"user_id": user["_id"]},
            {
                "$set": update_fields,
                "$setOnInsert": {"user_id": user["_id"]},
            },
            upsert=True,
        )
        profile = profiles.find_one({"user_id": user["_id"]})
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database error: {exc}",
        )

    return profile_out(profile)
