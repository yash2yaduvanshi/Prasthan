"""Journeys: a traveller checks in, and a family page shows when something is wrong.

The traveller sets two PINs. The normal PIN checks in. The help PIN looks exactly the same on the
traveller's screen but raises an alarm on the family page, for when someone is watching the phone.
Nothing sent to the traveller's screen may reveal that a help PIN exists or was used.
"""
from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from .config import settings
from .contacts import contacts_for
from .db import Event, Journey, now
from .places import CITIES, COUNTRIES, KNOWN_RISK, SOURCES, distance_km, locate, nearest_city, resolve
from .security import hash_pin, hash_token, new_token, pin_matches, seal, unseal

MAX_WRONG_PINS = 5
LOCK_MINUTES = 15
LONGEST_JOURNEY_DAYS = 180
MISMATCH_KM = 60  # cities and their airports are wide, so a smaller gap proves nothing


class Leg(BaseModel):
    place: str = Field(min_length=2, max_length=80)
    country: str = Field(max_length=60)
    date: dt.date | None = None

    @field_validator("country")
    @classmethod
    def known(cls, value: str) -> str:
        if value not in COUNTRIES:
            raise ValueError("Choose a country from the list.")
        return value


class NewJourney(BaseModel):
    traveller_name: str = Field(min_length=2, max_length=80)
    traveller_phone: str = Field("", max_length=20)
    family_name: str = Field(min_length=2, max_length=80)
    family_email: EmailStr | None = None
    pin: str = Field(pattern=r"^\d{4,6}$")
    help_pin: str = Field(pattern=r"^\d{4,6}$")
    interval_minutes: int
    legs: list[Leg] = Field(min_length=1, max_length=8)
    employer: str = Field("", max_length=160)
    agent_name: str = Field("", max_length=160)
    agent_licence: str = Field("", max_length=80)
    agent_contact: str = Field("", max_length=200)
    job_title: str = Field("", max_length=120)
    visa: str = Field("", max_length=20)
    open_points: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("interval_minutes")
    @classmethod
    def allowed_interval(cls, value: int) -> int:
        allowed = {360, 720, 1440} | ({1, 2} if settings.demo_mode else set())
        if value not in allowed:
            raise ValueError("Choose 6, 12 or 24 hours.")
        return value

    @field_validator("open_points")
    @classmethod
    def short(cls, value: list[str]) -> list[str]:
        return [v[:200] for v in value]

    @model_validator(mode="after")
    def different_pins(self) -> NewJourney:
        if self.pin == self.help_pin:
            raise ValueError("The two PINs must be different.")
        return self


class CheckIn(BaseModel):
    pin: str = Field(pattern=r"^\d{4,6}$")
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
    accuracy_m: float | None = Field(None, ge=0, le=10_000_000)
    # Why there is no live location. Asking for help must never depend on GPS, so this is allowed, but the family sees it.
    no_location: Literal["", "blocked", "unavailable", "insecure"] = ""
    place: str = Field("", max_length=80)
    note: str = Field("", max_length=300)
    end: bool = False

    @model_validator(mode="after")
    def live_location_or_a_reason(self) -> CheckIn:
        if self.lat is None or self.lon is None:
            if not self.no_location:
                raise ValueError("Share your live location to check in.")
            self.lat = self.lon = None
        else:
            self.no_location = ""
        return self


class PinError(Exception):
    def __init__(self, locked: bool):
        self.locked = locked


def grace(journey: Journey) -> dt.timedelta:
    return dt.timedelta(minutes=max(1, min(120, journey.interval_minutes // 6)))


def create(db: DbSession, new: NewJourney) -> tuple[str, str]:
    traveller, family = new_token(), new_token()
    journey = Journey(
        traveller_hash=hash_token(traveller), family_hash=hash_token(family),
        pin_hash=hash_pin(new.pin), help_pin_hash=hash_pin(new.help_pin),
        # The family link is kept, encrypted, only so alert emails can include it.
        details=seal({**new.model_dump(mode="json", exclude={"pin", "help_pin"}), "family_token": family}),
        interval_minutes=new.interval_minutes,
        next_due_at=now() + dt.timedelta(minutes=new.interval_minutes),
        delete_after=now() + dt.timedelta(days=LONGEST_JOURNEY_DAYS))
    journey.events.append(Event(kind="started", details=seal({})))
    db.add(journey)
    db.commit()
    return traveller, family


def find(db: DbSession, token: str, role: Literal["traveller", "family"]) -> Journey | None:
    column = Journey.traveller_hash if role == "traveller" else Journey.family_hash
    return db.scalar(select(Journey).where(column == hash_token(token)))


def _typed_place_is_wrong(entry: CheckIn, borders: tuple[str, ...]) -> bool:
    """Whether the typed place is clearly not where the phone is. Places we don't know are not judged."""
    typed = resolve(entry.place)
    if not typed:
        return False
    if not typed.is_city:
        return bool(borders) and typed.country not in borders
    _, lat, lon, _ = CITIES[typed.name]
    return distance_km(entry.lat, entry.lon, lat, lon) - (entry.accuracy_m or 0) / 1000 > MISMATCH_KM


def _position(entry: CheckIn) -> dict:
    """Where the traveller is. The phone's live location decides. A typed place is only what someone wrote."""
    if entry.lat is not None and entry.lon is not None:
        where = locate(entry.lat, entry.lon)
        return {"lat": round(entry.lat, 4), "lon": round(entry.lon, 4), "accuracy_m": entry.accuracy_m,
                "country": where.country, "borders": list(where.borders), "risk": where.risk, "place": entry.place,
                "near": nearest_city(entry.lat, entry.lon), "mismatch": _typed_place_is_wrong(entry, where.borders)}
    place = resolve(entry.place)
    if place:
        return {"no_location": entry.no_location, "place": entry.place, "country": place.country, "borders": [place.country],
                "risk": place.name if place.name in KNOWN_RISK else None}
    return {"no_location": entry.no_location, "place": entry.place, "country": None, "borders": [], "risk": None}


def check_in(db: DbSession, journey: Journey, entry: CheckIn) -> None:
    if journey.locked_until and journey.locked_until > now():
        raise PinError(locked=True)
    # Always test both, so response time does not show which PIN was used.
    normal, asks_help = pin_matches(entry.pin, journey.pin_hash), pin_matches(entry.pin, journey.help_pin_hash)
    if not normal and not asks_help:
        journey.wrong_pins += 1
        if journey.wrong_pins >= MAX_WRONG_PINS:
            journey.wrong_pins, journey.locked_until = 0, now() + dt.timedelta(minutes=LOCK_MINUTES)
            journey.events.append(Event(kind="wrong_pin", details=seal({})))
        db.commit()
        raise PinError(locked=bool(journey.locked_until and journey.locked_until > now()))
    journey.wrong_pins, journey.locked_until = 0, None
    details = {**_position(entry), "note": entry.note}
    kind = "help" if asks_help else ("ended" if entry.end else "checkin")
    if asks_help:
        journey.help_at = journey.help_at or now()
        details["looked_like"] = "ended" if entry.end else "checkin"
    if entry.end:
        journey.ended_at = now()
        if not asks_help:
            journey.delete_after = now() + dt.timedelta(days=settings.retention_days)
    journey.next_due_at = now() + dt.timedelta(minutes=journey.interval_minutes)
    journey.events.append(Event(kind=kind, details=seal(details)))
    db.commit()


def alerts(journey: Journey) -> list[dict]:
    """Every current alarm, most serious first."""
    details = unseal(journey.details)
    planned = {"India"} | {leg["country"] for leg in details["legs"]}
    found = []
    if journey.help_at:
        found.append({"kind": "help", "at": journey.help_at})
    moves = [(e, unseal(e.details)) for e in journey.events if e.kind in ("checkin", "help", "ended")]
    if moves:
        last_event, last = moves[-1]
        # Turning location off must not clear an alarm, so the last live position still counts.
        live = [m for m in moves if m[1].get("lat") is not None]
        spots = [live[-1], moves[-1]] if live and last.get("no_location") else [moves[-1]]
        risky = [(e, spot) for e, spot in spots if spot.get("risk")]
        # Near a border the map cannot tell the side, so only alert when no planned country is close.
        away = [(e, spot) for e, spot in spots if spot.get("country") and not planned & set(spot.get("borders") or [spot["country"]])]
        for event, spot in risky[:1]:
            found.append({"kind": "risk_place", "at": event.at, "place": spot["risk"], "source": SOURCES[KNOWN_RISK[spot["risk"]]]})
        for event, spot in away[:1]:
            found.append({"kind": "off_route", "at": event.at, "place": spot["country"]})
        if last.get("mismatch"):
            found.append({"kind": "place_mismatch", "at": last_event.at, "place": last["place"]})
    if not journey.ended_at and now() > journey.next_due_at + grace(journey):
        found.append({"kind": "missed", "at": journey.next_due_at})
    if moves and moves[-1][1].get("no_location"):
        found.append({"kind": "no_location", "at": moves[-1][0].at})
    if any(e.kind == "wrong_pin" for e in journey.events):
        last = [e for e in journey.events if e.kind == "wrong_pin"][-1]
        if not any(e.kind in ("checkin", "ended") and e.id > last.id for e in journey.events):
            found.append({"kind": "wrong_pin", "at": last.at})
    return found


def traveller_view(journey: Journey) -> dict:
    """Safe to show while someone else looks at the phone."""
    details = unseal(journey.details)
    last = [e for e in journey.events if e.kind in ("checkin", "help", "ended")]
    return {
        "traveller_name": details["traveller_name"], "family_name": details["family_name"],
        "legs": details["legs"], "next_due_at": journey.next_due_at, "ended": journey.ended_at is not None,
        "last_check_in_at": last[-1].at if last else None, "interval_minutes": journey.interval_minutes,
    }


def family_view(journey: Journey) -> dict:
    details = unseal(journey.details)
    details.pop("family_token", None)
    events = [{"kind": e.kind, "at": e.at, **unseal(e.details)} for e in journey.events]
    countries = [leg["country"] for leg in details["legs"]]
    # Near a border, list the missions on both sides.
    seen = [c for e in events for c in (e.get("borders") or [])]
    return {
        **details, "created_at": journey.created_at, "next_due_at": journey.next_due_at, "ended_at": journey.ended_at,
        "alerts": alerts(journey), "events": events, "now": now(), "delete_after": journey.delete_after,
        "contacts": contacts_for([c for c in dict.fromkeys([*reversed(seen), *reversed(countries)]) if c != "India"]),
    }


def purge_expired(db: DbSession) -> int:
    old = db.scalars(select(Journey).where(Journey.delete_after < now())).all()
    for journey in old:
        db.delete(journey)
    db.commit()
    return len(old)
