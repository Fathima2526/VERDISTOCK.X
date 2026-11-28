
from datetime import datetime, date
from sqlalchemy import (
    String, Integer, Float, Date, DateTime,
    ForeignKey, Text
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(80), default="General")
    stock: Mapped[int] = mapped_column(Integer, default=0)
    reorder_point: Mapped[int] = mapped_column(Integer, default=10)
    unit_cost: Mapped[float] = mapped_column(Float, default=0)
    daily_demand: Mapped[float] = mapped_column(Float, default=1)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    reliability: Mapped[float] = mapped_column(Float, default=0.9)
    lead_time_days: Mapped[int] = mapped_column(Integer, default=5)
    unit_price_factor: Mapped[float] = mapped_column(Float, default=1.0)
    status: Mapped[str] = mapped_column(String(30), default="active")


class Mission(Base):
    __tablename__ = "missions"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(180))
    status: Mapped[str] = mapped_column(String(30), default="completed")
    summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    activities: Mapped[list["AgentActivity"]] = relationship(
        back_populates="mission",
        cascade="all, delete-orphan"
    )


class AgentActivity(Base):
    __tablename__ = "agent_activities"

    id: Mapped[int] = mapped_column(primary_key=True)

    mission_id: Mapped[int | None] = mapped_column(
        ForeignKey("missions.id"),
        nullable=True
    )

    agent: Mapped[str] = mapped_column(String(100))

    # What this agent is responsible for
    task: Mapped[str] = mapped_column(Text, default="")

    # Current execution state
    status: Mapped[str] = mapped_column(
        String(30),
        default="pending"
    )

    # Data received by this agent (JSON stored as text)
    input_data: Mapped[str] = mapped_column(
        Text,
        default="{}"
    )

    # Actual result produced by this agent (JSON stored as text)
    output_data: Mapped[str] = mapped_column(
        Text,
        default="{}"
    )

    # Name of the next agent receiving this result
    handoff_to: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    # Execution timestamps
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    # Human-readable activity message
    message: Mapped[str] = mapped_column(Text, default="")

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )

    mission: Mapped[Mission | None] = relationship(
        back_populates="activities"
    )


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(primary_key=True)
    mission_id: Mapped[int] = mapped_column(ForeignKey("missions.id"))
    title: Mapped[str] = mapped_column(String(180))
    details: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    action: Mapped[str] = mapped_column(String(100))
    details: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )
