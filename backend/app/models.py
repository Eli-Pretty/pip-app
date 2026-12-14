"""Database tables, defined with SQLAlchemy 2.0 typed declarative models."""

import enum
from datetime import UTC, date, datetime

from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.game_rules import MAX_HEALTH


def utcnow() -> datetime:
    return datetime.now(UTC)


def enum_column(enum_class: type[enum.Enum]) -> Enum:
    """Store enums as plain text (their values), not native Postgres enums.

    Native enums are awkward to change in migrations; text is simpler and
    the application validates the values anyway.
    """
    return Enum(
        enum_class,
        native_enum=False,
        length=20,
        values_callable=lambda e: [member.value for member in e],
    )


class RecurrenceType(enum.Enum):
    ONCE = "once"
    DAILY = "daily"
    WEEKLY = "weekly"
    SPECIFIC_DAYS = "specific_days"
    MONTHLY = "monthly"


class TaskStatus(enum.Enum):
    ACTIVE = "active"
    PAUSED = "paused"


class OccurrenceStatus(enum.Enum):
    PENDING = "pending"  # due today (or later) and not completed
    DONE = "done"  # completed on time; game rules applied
    MISSED = "missed"  # due date passed; damage already applied (once)
    DONE_LATE = "done_late"  # completed after a miss; no game effects


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Clerk owns authentication, so we only store its user id, no password.
    clerk_user_id: Mapped[str] = mapped_column(String(255), unique=True)
    timezone: Mapped[str] = mapped_column(String(64), default="America/Edmonton")
    # Daily reward cap bookkeeping. completions_date says which local day the
    # counter belongs to, so it can be reset lazily when the day changes.
    completions_today: Mapped[int] = mapped_column(Integer, default=0)
    completions_date: Mapped[date | None] = mapped_column(Date, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    pet: Mapped["Pet"] = relationship(back_populates="user", uselist=False)
    tasks: Mapped[list["Task"]] = relationship(back_populates="user")


class Pet(Base):
    __tablename__ = "pets"

    id: Mapped[int] = mapped_column(primary_key=True)
    # unique=True makes this a strict one-to-one with User.
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    name: Mapped[str] = mapped_column(String(50), default="Pip")
    species: Mapped[str] = mapped_column(String(30), default="corgi")
    health: Mapped[int] = mapped_column(Integer, default=MAX_HEALTH)
    # Spendable balance, earned from overflow healing.
    surplus_points: Mapped[int] = mapped_column(Integer, default=0)

    user: Mapped[User] = relationship(back_populates="pet")
    upgrades: Mapped[list["PetUpgrade"]] = relationship(back_populates="pet")


class PetUpgrade(Base):
    __tablename__ = "pet_upgrades"
    # A pet can own each upgrade only once.
    __table_args__ = (UniqueConstraint("pet_id", "upgrade_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    pet_id: Mapped[int] = mapped_column(ForeignKey("pets.id"))
    upgrade_key: Mapped[str] = mapped_column(String(50))
    purchased_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    pet: Mapped[Pet] = relationship(back_populates="upgrades")


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    recurrence_type: Mapped[RecurrenceType] = mapped_column(enum_column(RecurrenceType))
    # For SPECIFIC_DAYS: weekday numbers, Monday=0 ... Sunday=6.
    days_of_week: Mapped[list[int] | None] = mapped_column(JSON, default=None)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date, default=None)
    status: Mapped[TaskStatus] = mapped_column(
        enum_column(TaskStatus), default=TaskStatus.ACTIVE
    )
    missed_streak: Mapped[int] = mapped_column(Integer, default=0)
    # Occurrences have been generated up to and including this date.
    generated_through: Mapped[date | None] = mapped_column(Date, default=None)
    # Soft delete keeps history intact (damage already applied stays applied).
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    user: Mapped[User] = relationship(back_populates="tasks")
    occurrences: Mapped[list["TaskOccurrence"]] = relationship(back_populates="task")


class TaskOccurrence(Base):
    __tablename__ = "task_occurrences"
    # Two occurrences of one task can never share a date. This also guards
    # against generating the same occurrence twice.
    __table_args__ = (UniqueConstraint("task_id", "due_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"), index=True)
    due_date: Mapped[date] = mapped_column(Date)
    # Status doubles as the "damage already applied" marker: an occurrence
    # leaves PENDING exactly once, in the same transaction as its damage.
    status: Mapped[OccurrenceStatus] = mapped_column(
        enum_column(OccurrenceStatus), default=OccurrenceStatus.PENDING
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )

    task: Mapped[Task] = relationship(back_populates="occurrences")
