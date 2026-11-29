from datetime import date, datetime, time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator

SERVICE_NAMES = {
    "Plumber",
    "Electrician",
    "Carpenter",
    "Painter",
    "Cleaning",
    "AC Repair",
    "Mason",
    "Gardener",
}


class LoginIn(BaseModel):
    email: EmailStr
    password: SecretStr = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class RegisterIn(LoginIn):
    password: SecretStr = Field(min_length=12, max_length=256)
    name: str = Field(min_length=2, max_length=120)
    role: Literal["user", "worker"]
    phone: str | None = Field(default=None, max_length=32)
    city: str = Field(min_length=2, max_length=80)
    address: str | None = Field(default=None, max_length=255)
    service: str | None = None
    experience: str | None = Field(default=None, max_length=32)
    hourly_rate: Decimal | None = Field(default=None, gt=0, le=100000)
    about: str = Field(default="", max_length=600)

    @field_validator("name", "city", "phone", "address", "about", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("service")
    @classmethod
    def validate_service(cls, value):
        if value is not None and value not in SERVICE_NAMES:
            raise ValueError("Choose a supported service")
        return value


class UserOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    role: Literal["user", "worker", "admin"]
    city: str | None = None
    phone: str | None = None
    address: str | None = None


class WorkerOut(BaseModel):
    id: str
    name: str
    city: str
    service: str
    experience: str
    hourly_rate: Decimal
    about: str
    available: bool
    approved: bool = False
    rating: float | None = None
    review_count: int = 0


class WorkerProfileUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=32)
    city: str = Field(min_length=2, max_length=80)
    service: str
    experience: str = Field(min_length=1, max_length=32)
    hourly_rate: Decimal = Field(gt=0, le=100000)
    about: str = Field(default="", max_length=600)
    available: bool

    @field_validator("service")
    @classmethod
    def validate_service(cls, value):
        if value not in SERVICE_NAMES:
            raise ValueError("Choose a supported service")
        return value


class BookingCreate(BaseModel):
    worker_id: str = Field(min_length=36, max_length=36)
    scheduled_date: date
    scheduled_time: time
    address: str = Field(min_length=5, max_length=255)
    problem: str = Field(min_length=5, max_length=1000)

    @field_validator("scheduled_date")
    @classmethod
    def date_is_not_in_the_past(cls, value: date) -> date:
        if value < date.today():
            raise ValueError("Choose today or a future date")
        return value


class BookingStatusUpdate(BaseModel):
    status: Literal["confirmed", "completed"]


class BookingOut(BaseModel):
    id: str
    user_id: str
    worker_id: str
    service: str
    scheduled_date: date
    scheduled_time: time
    address: str | None = None
    problem: str
    status: str
    customer_name: str | None = None
    worker_name: str | None = None
    hourly_rate: Decimal | None = None


class JobCreate(BaseModel):
    title: str = Field(min_length=4, max_length=120)
    service: str
    description: str = Field(min_length=10, max_length=1500)
    city: str = Field(min_length=2, max_length=80)
    address: str = Field(min_length=5, max_length=255)
    budget: Decimal | None = Field(default=None, gt=0, le=10000000)
    requested_date: date | None = None
    requested_time: time | None = None

    @field_validator("service")
    @classmethod
    def validate_service(cls, value):
        if value not in SERVICE_NAMES:
            raise ValueError("Choose a supported service")
        return value


class JobOut(BaseModel):
    id: str
    title: str
    service: str
    description: str
    city: str
    budget: Decimal | None
    requested_date: date | None
    requested_time: time | None
    status: str
    applicant_count: int = 0
    address: str | None = None


class JobApplicationCreate(BaseModel):
    message: str = Field(default="", max_length=800)


class JobApplicationOut(BaseModel):
    id: str
    job_id: str
    worker_id: str
    worker_name: str
    service: str
    city: str
    experience: str
    message: str
    status: str


class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    text: str = Field(default="", max_length=1200)


class ReviewOut(BaseModel):
    id: str
    user_id: str
    worker_id: str
    rating: int
    text: str
    created_at: datetime


class AdminUserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: EmailStr
    role: str
    is_active: bool
