from datetime import datetime
from typing import NotRequired, TypedDict

from bson import ObjectId


class UserDocument(TypedDict):
    _id: ObjectId
    name: str
    email: str
    password_hash: str
    created_at: datetime


class ProfileDocument(TypedDict):
    _id: ObjectId
    user_id: ObjectId
    categories: NotRequired[list[str] | None]
    stage: NotRequired[str | None]
    sector: NotRequired[str | None]
    location: NotRequired[str | None]
    funding_min: NotRequired[float | None]
    funding_max: NotRequired[float | None]
    business_name: NotRequired[str | None]
    updated_at: datetime
