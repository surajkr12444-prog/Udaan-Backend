from __future__ import annotations
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import hashlib, secrets

from bson import ObjectId
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import DuplicateKeyError, PyMongoError

from .catalog import rank_schemes
from .config import settings
from .database import client, ensure_indexes, otps, ping_database, profiles, users
from .schemas import (
    AuthResponse, DashboardResponse, LoginRequest, ProfileResponse, ProfileUpdate,
    RecommendationsResponse, SendOtpRequest, SignupRequest, UserResponse, VerifyOtpRequest,
)
from .security import create_access_token, get_current_user, hash_password, verify_password


def now_utc(): return datetime.now(timezone.utc)
def digits(value: str) -> str: return "".join(ch for ch in value if ch.isdigit())
def otp_hash(value: str) -> str: return hashlib.sha256(value.encode()).hexdigest()


def completion(profile: dict | None) -> int:
    if not profile: return 0
    points = 0
    if profile.get("first_name"): points += 8
    if profile.get("last_name"): points += 8
    if profile.get("address"): points += 9
    if profile.get("mobile_verified"): points += 10
    status_value = profile.get("occupation_status")
    if status_value:
        points += 10
        if status_value in {"student", "unemployed"}: points += 5
        elif profile.get("job_title") or profile.get("annual_income") is not None: points += 5
    for key in ("business_name", "business_sector", "business_stage", "business_location", "business_address"):
        if profile.get(key): points += 8
    if profile.get("funding_min") is not None and profile.get("funding_max") is not None: points += 8
    if profile.get("category"): points += 2
    return min(points, 100)


def business_complete(profile: dict | None) -> bool:
    if not profile: return False
    needed = ["business_name", "business_sector", "business_stage", "business_location", "business_address", "category"]
    return all(profile.get(k) for k in needed) and profile.get("funding_min") is not None and profile.get("funding_max") is not None


def profile_for(user: dict) -> dict | None:
    return profiles.find_one({"user_id": user["_id"]})


def user_out(user: dict, profile: dict | None = None) -> UserResponse:
    p = profile if profile is not None else profile_for(user)
    return UserResponse(
        id=str(user["_id"]), username=user["username"], email=user["email"],
        first_name=(p or {}).get("first_name") or user.get("first_name"),
        last_name=(p or {}).get("last_name") or user.get("last_name"),
        profile_completion=completion(p), business_complete=business_complete(p),
    )


def profile_out(user: dict, profile: dict | None) -> ProfileResponse:
    p = profile or {}
    return ProfileResponse(
        username=user.get("username"), email=user.get("email"), first_name=p.get("first_name"), middle_name=p.get("middle_name"),
        last_name=p.get("last_name"), address=p.get("address"), mobile=p.get("mobile"), mobile_verified=bool(p.get("mobile_verified")),
        occupation_status=p.get("occupation_status"), job_title=p.get("job_title"), annual_income=p.get("annual_income"),
        business_name=p.get("business_name"), business_sector=p.get("business_sector"), business_stage=p.get("business_stage"),
        business_location=p.get("business_location"), business_address=p.get("business_address"), funding_min=p.get("funding_min"),
        funding_max=p.get("funding_max"), category=p.get("category"), is_business_owner=bool(p.get("is_business_owner")), completion=completion(p),
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        ensure_indexes(); ping_database(); print(f"Connected to MongoDB database: {settings.mongodb_db}")
    except PyMongoError as exc:
        print(f"MongoDB startup warning: {exc}")
    yield
    client.close()

app = FastAPI(title="Udaan Backend", version="3.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/")
def root(): return {"service":"Udaan Backend","status":"ok","version":"3.0.0"}

@app.get("/api/health")
def health():
    try:
        ping_database(); return {"status":"ok","database":"mongodb","database_name":settings.mongodb_db}
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}")

@app.post("/api/auth/send-otp")
def send_otp(payload: SendOtpRequest):
    mobile = digits(payload.mobile)
    code = f"{secrets.randbelow(1_000_000):06d}"
    try:
        otps.update_one({"mobile":mobile},{"$set":{"otp_hash":otp_hash(code),"verified":False,"expires_at":now_utc()+timedelta(minutes=5),"updated_at":now_utc()}},upsert=True)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"Database error: {exc}")
    response = {"message":"OTP generated for verification."}
    if settings.otp_debug: response["dev_otp"] = code
    return response

@app.post("/api/auth/verify-otp")
def verify_otp(payload: VerifyOtpRequest):
    mobile = digits(payload.mobile)
    try: record = otps.find_one({"mobile":mobile})
    except PyMongoError as exc: raise HTTPException(status_code=503, detail=f"Database error: {exc}")
    if not record or record.get("expires_at") is None or record["expires_at"] < now_utc(): raise HTTPException(status_code=400, detail="OTP expired. Request a new OTP.")
    if not secrets.compare_digest(record.get("otp_hash",""), otp_hash(payload.otp.strip())): raise HTTPException(status_code=400, detail="Incorrect OTP")
    otps.update_one({"mobile":mobile},{"$set":{"verified":True,"verified_at":now_utc()}})
    return {"verified":True}

@app.post("/api/auth/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest):
    email = payload.email.lower().strip(); username = payload.username.lower().strip(); mobile = digits(payload.mobile)
    try:
        if users.find_one({"email":email},{"_id":1}): raise HTTPException(status_code=409, detail="An account with this email already exists")
        if users.find_one({"username":username},{"_id":1}): raise HTTPException(status_code=409, detail="This username is already taken")
        otp_record = otps.find_one({"mobile":mobile,"verified":True})
        if not otp_record: raise HTTPException(status_code=400, detail="Verify your mobile number before creating the account")
        if payload.occupation_status in {"employed", "self_employed"} and (not payload.job_title or payload.annual_income is None):
            raise HTTPException(status_code=422, detail="Job/role and annual income are required for employed or self-employed users")
        if not payload.skip_business:
            required_business = [payload.business_name,payload.business_sector,payload.business_stage,payload.business_location,payload.business_address,payload.category]
            if not all(required_business) or payload.funding_min is None or payload.funding_max is None:
                raise HTTPException(status_code=422, detail="Complete the business details or choose 'Skip business for now'.")
        user = {"email":email,"username":username,"password_hash":hash_password(payload.password),"first_name":payload.first_name.strip(),"last_name":payload.last_name.strip(),"created_at":now_utc()}
        result = users.insert_one(user); user["_id"] = result.inserted_id
        p = {"user_id":result.inserted_id,"first_name":payload.first_name.strip(),"middle_name":(payload.middle_name or "").strip() or None,"last_name":payload.last_name.strip(),"address":payload.address.strip(),"mobile":mobile,"mobile_verified":True,"occupation_status":payload.occupation_status,"job_title":(payload.job_title or "").strip() or None,"annual_income":payload.annual_income,"is_business_owner":payload.is_business_owner,"updated_at":now_utc()}
        if not payload.skip_business:
            p.update({"business_name":payload.business_name,"business_sector":payload.business_sector,"business_stage":payload.business_stage,"business_location":payload.business_location,"business_address":payload.business_address,"funding_min":payload.funding_min,"funding_max":payload.funding_max,"category":payload.category})
        profiles.insert_one(p)
    except HTTPException: raise
    except DuplicateKeyError: raise HTTPException(status_code=409, detail="Email or username already exists")
    except PyMongoError as exc: raise HTTPException(status_code=503, detail=f"Database error: {exc}")
    return AuthResponse(access_token=create_access_token(result.inserted_id), user=user_out(user,p))

@app.post("/api/auth/login", response_model=AuthResponse)
def login_route(payload: LoginRequest):
    identifier = payload.identifier.lower().strip()
    query = {"email":identifier} if "@" in identifier else {"username":identifier}
    try: user = users.find_one(query)
    except PyMongoError as exc: raise HTTPException(status_code=503, detail=f"Database error: {exc}")
    if not user or not verify_password(payload.password,user["password_hash"]): raise HTTPException(status_code=401, detail="Incorrect email/username or password")
    p = profile_for(user)
    return AuthResponse(access_token=create_access_token(user["_id"]), user=user_out(user,p))

@app.get("/api/auth/me", response_model=UserResponse)
def me_route(user:dict=Depends(get_current_user)):
    try: p=profile_for(user)
    except PyMongoError as exc: raise HTTPException(status_code=503, detail=f"Database error: {exc}")
    return user_out(user,p)

@app.get("/api/profile", response_model=ProfileResponse)
def get_profile(user:dict=Depends(get_current_user)):
    try: p=profile_for(user)
    except PyMongoError as exc: raise HTTPException(status_code=503, detail=f"Database error: {exc}")
    return profile_out(user,p)

@app.put("/api/profile", response_model=ProfileResponse)
def update_profile(payload:ProfileUpdate,user:dict=Depends(get_current_user)):
    update = payload.model_dump(exclude_unset=True); update["updated_at"] = now_utc()
    try:
        profiles.update_one({"user_id":user["_id"]},{"$set":update,"$setOnInsert":{"user_id":user["_id"],"mobile_verified":False}},upsert=True)
        p=profile_for(user)
    except PyMongoError as exc: raise HTTPException(status_code=503, detail=f"Database error: {exc}")
    return profile_out(user,p)

@app.get("/api/dashboard", response_model=DashboardResponse)
def dashboard(user:dict=Depends(get_current_user)):
    try: p=profile_for(user) or {}
    except PyMongoError as exc: raise HTTPException(status_code=503, detail=f"Database error: {exc}")
    ranked=rank_schemes(p); good=[x for x in ranked if x[1]>=60]; eligible=[x for x in good if x[2] in {"Loan","Subsidy"}]
    return DashboardResponse(profile_completion=completion(p),matched_schemes=len(good),eligible_loans=len(eligible),saved_schemes=0,best_match_score=ranked[0][1] if ranked else 0,business_complete=business_complete(p))

@app.get("/api/schemes/recommendations", response_model=RecommendationsResponse)
def recommendations(user:dict=Depends(get_current_user)):
    try: p=profile_for(user) or {}
    except PyMongoError as exc: raise HTTPException(status_code=503, detail=f"Database error: {exc}")
    return RecommendationsResponse(scheme_ids=[sid for sid,_,_ in rank_schemes(p)])
