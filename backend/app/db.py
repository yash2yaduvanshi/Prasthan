"""Database tables. Only journeys are stored; offer checks are never saved."""
from __future__ import annotations

import datetime as dt

from sqlalchemy import DateTime, ForeignKey, Integer, LargeBinary, String, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
from sqlalchemy.types import TypeDecorator

from .config import settings

_url = settings.database_url.replace("postgres://", "postgresql+psycopg://", 1)
if _url.startswith("postgresql://"):
    _url = _url.replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(_url, pool_pre_ping=True,
                       connect_args={"check_same_thread": False} if _url.startswith("sqlite") else {})
if _url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _pragmas(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA busy_timeout=5000")

Session = sessionmaker(engine, expire_on_commit=False)


def now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class UTC(TypeDecorator):
    """SQLite drops time zones, so put UTC back when reading."""
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value, dialect):
        return value.replace(tzinfo=dt.timezone.utc) if value is not None and value.tzinfo is None else value


class Base(DeclarativeBase):
    pass


class Journey(Base):
    __tablename__ = "journeys"
    id: Mapped[int] = mapped_column(primary_key=True)
    traveller_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    family_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    pin_hash: Mapped[str] = mapped_column(String(128))
    help_pin_hash: Mapped[str] = mapped_column(String(128))
    details: Mapped[bytes] = mapped_column(LargeBinary)  # encrypted
    interval_minutes: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[dt.datetime] = mapped_column(UTC, default=now)
    next_due_at: Mapped[dt.datetime] = mapped_column(UTC, index=True)
    ended_at: Mapped[dt.datetime | None] = mapped_column(UTC, default=None)
    delete_after: Mapped[dt.datetime] = mapped_column(UTC, index=True)
    help_at: Mapped[dt.datetime | None] = mapped_column(UTC, default=None)
    wrong_pins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[dt.datetime | None] = mapped_column(UTC, default=None)
    notified: Mapped[str] = mapped_column(String(200), default="")
    events: Mapped[list[Event]] = relationship(cascade="all, delete-orphan", order_by="Event.id", back_populates="journey")


class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(primary_key=True)
    journey_id: Mapped[int] = mapped_column(ForeignKey("journeys.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(20))  # started, checkin, help, ended, wrong_pin
    at: Mapped[dt.datetime] = mapped_column(UTC, default=now)
    details: Mapped[bytes] = mapped_column(LargeBinary)  # encrypted
    journey: Mapped[Journey] = relationship(back_populates="events")


def create_tables() -> None:
    Base.metadata.create_all(engine)
