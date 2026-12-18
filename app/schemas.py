from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Budget = Literal["budget", "mid", "luxury"]


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def lower_case_email(cls, email: str) -> str:
        return email.lower()


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lower_case_email(cls, email: str) -> str:
        return email.lower()


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str


class TripCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=100)
    destination: str = Field(min_length=1, max_length=100)
    start_date: date
    end_date: date
    travellers: int = Field(default=1, ge=1, le=20)
    budget: Budget = "mid"
    interests: str = Field(default="", max_length=300)
    notes: str = Field(default="", max_length=1000)


class TripUpdate(BaseModel):
    """Only the fields sent are changed. A field sent as null is left as it is."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=1, max_length=100)
    destination: str | None = Field(default=None, min_length=1, max_length=100)
    start_date: date | None = None
    end_date: date | None = None
    travellers: int | None = Field(default=None, ge=1, le=20)
    budget: Budget | None = None
    interests: str | None = Field(default=None, max_length=300)
    notes: str | None = Field(default=None, max_length=1000)


class TripOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    destination: str
    start_date: date
    end_date: date
    travellers: int
    budget: Budget
    interests: str
    notes: str
    created_at: datetime
    updated_at: datetime


class ItineraryCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    instructions: str = Field(default="", max_length=500)


class ItineraryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    content: str
    instructions: str
    model: str
    latency_ms: int
    created_at: datetime
