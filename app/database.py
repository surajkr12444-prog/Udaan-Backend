from pymongo import ASCENDING, MongoClient
from pymongo.database import Database
from .config import settings

client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=8000, connectTimeoutMS=8000, socketTimeoutMS=8000, tz_aware=True)
db: Database = client[settings.mongodb_db]
users = db["users"]
profiles = db["profiles"]
otps = db["otp_verifications"]


def ensure_indexes() -> None:
    users.create_index([("email", ASCENDING)], unique=True, name="unique_user_email")
    users.create_index([("username", ASCENDING)], unique=True, name="unique_username")
    profiles.create_index([("user_id", ASCENDING)], unique=True, name="unique_profile_user")
    otps.create_index([("mobile", ASCENDING)], unique=True, name="unique_mobile_otp")
    otps.create_index("expires_at", expireAfterSeconds=0, name="otp_ttl")


def ping_database() -> None:
    client.admin.command("ping")
