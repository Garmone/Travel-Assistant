from datetime import date

from fastapi import APIRouter, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import DbSession
from app.errors import ApiError, invalid_field
from app.models import Trip, User
from app.schemas import TripCreate, TripOut, TripUpdate
from app.security import CurrentUser

router = APIRouter(prefix="/api/trips", tags=["trips"])

MAX_TRIP_DAYS = 14


def get_owned_trip(db: Session, user: User, trip_id: int) -> Trip:
    """The trip, if it exists and belongs to the user. Otherwise 404, so IDs of other
    users' trips look exactly like IDs that don't exist."""
    trip = db.scalar(select(Trip).where(Trip.id == trip_id, Trip.user_id == user.id))
    if trip is None:
        raise ApiError(404, "trip_not_found", "Trip not found.")
    return trip


def check_dates(start_date: date, end_date: date) -> None:
    if end_date < start_date:
        raise invalid_field("end_date", "The end date can't be before the start date.")
    if (end_date - start_date).days + 1 > MAX_TRIP_DAYS:
        raise invalid_field("end_date", f"A trip can last at most {MAX_TRIP_DAYS} days.")


@router.get("", response_model=list[TripOut])
def list_trips(user: CurrentUser, db: DbSession) -> list[Trip]:
    """The user's trips, newest first."""
    query = select(Trip).where(Trip.user_id == user.id).order_by(Trip.id.desc())
    return list(db.scalars(query))


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TripOut)
def create_trip(body: TripCreate, user: CurrentUser, db: DbSession) -> Trip:
    check_dates(body.start_date, body.end_date)
    trip = Trip(user_id=user.id, **body.model_dump())
    db.add(trip)
    db.commit()
    db.refresh(trip)
    return trip


@router.get("/{trip_id}", response_model=TripOut)
def get_trip(trip_id: int, user: CurrentUser, db: DbSession) -> Trip:
    return get_owned_trip(db, user, trip_id)


@router.patch("/{trip_id}", response_model=TripOut)
def update_trip(trip_id: int, body: TripUpdate, user: CurrentUser, db: DbSession) -> Trip:
    trip = get_owned_trip(db, user, trip_id)
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    check_dates(changes.get("start_date", trip.start_date), changes.get("end_date", trip.end_date))
    for field, value in changes.items():
        setattr(trip, field, value)
    db.commit()
    db.refresh(trip)
    return trip


@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trip(trip_id: int, user: CurrentUser, db: DbSession) -> None:
    """Delete the trip. Its itineraries go with it (ON DELETE CASCADE)."""
    trip = get_owned_trip(db, user, trip_id)
    db.delete(trip)
    db.commit()
