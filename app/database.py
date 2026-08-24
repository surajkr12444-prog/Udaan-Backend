from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

from .config import settings


client = MongoClient(
    settings.mongodb_uri,
    serverSelectionTimeoutMS=8000,
    connectTimeoutMS=8000,
    socketTimeoutMS=8000,
)

db: Database = client[settings.mongodb_db]
users = db["users"]
profiles = db["profiles"]


def ensure_indexes() -> None:
    users.create_index([("email", ASCENDING)], unique=True, name="unique_user_email")
    profiles.create_index([("user_id", ASCENDING)], unique=True, name="unique_profile_user")


def ping_database() -> None:
    client.admin.command("ping")
