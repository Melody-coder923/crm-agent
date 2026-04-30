"""SQLAlchemy models with Salesforce-compatible field naming."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"

    Id: Mapped[str] = mapped_column(String(20), primary_key=True)
    Name: Mapped[str] = mapped_column(String(255), nullable=False)
    Industry: Mapped[str | None] = mapped_column(String(64))
    AnnualRevenue: Mapped[int | None] = mapped_column(Integer)
    Health_Score__c: Mapped[int | None] = mapped_column(Integer)
    OwnerId: Mapped[str | None] = mapped_column(String(20))
    CreatedDate: Mapped[str] = mapped_column(String(32), default=_utc_now_iso)

    contacts: Mapped[list["Contact"]] = relationship(back_populates="account", cascade="all, delete-orphan")
    opportunities: Mapped[list["Opportunity"]] = relationship(back_populates="account", cascade="all, delete-orphan")
    cases: Mapped[list["Case"]] = relationship(back_populates="account", cascade="all, delete-orphan")


class Contact(Base):
    __tablename__ = "contacts"

    Id: Mapped[str] = mapped_column(String(20), primary_key=True)
    AccountId: Mapped[str | None] = mapped_column(String(20), ForeignKey("accounts.Id"))
    Name: Mapped[str] = mapped_column(String(255), nullable=False)
    Email: Mapped[str | None] = mapped_column(String(255))
    Phone: Mapped[str | None] = mapped_column(String(64))
    Title: Mapped[str | None] = mapped_column(String(128))

    account: Mapped[Account | None] = relationship(back_populates="contacts")


class Opportunity(Base):
    __tablename__ = "opportunities"

    Id: Mapped[str] = mapped_column(String(20), primary_key=True)
    AccountId: Mapped[str | None] = mapped_column(String(20), ForeignKey("accounts.Id"))
    Name: Mapped[str] = mapped_column(String(255), nullable=False)
    StageName: Mapped[str | None] = mapped_column(String(64))
    Amount: Mapped[int | None] = mapped_column(Integer)
    CloseDate: Mapped[str | None] = mapped_column(String(32))
    Probability: Mapped[int | None] = mapped_column(Integer)
    Last_Activity_Days__c: Mapped[int | None] = mapped_column(Integer)

    account: Mapped[Account | None] = relationship(back_populates="opportunities")


class Case(Base):
    __tablename__ = "cases"

    Id: Mapped[str] = mapped_column(String(20), primary_key=True)
    AccountId: Mapped[str | None] = mapped_column(String(20), ForeignKey("accounts.Id"))
    Subject: Mapped[str | None] = mapped_column(String(255))
    Priority: Mapped[str | None] = mapped_column(String(32))
    Status: Mapped[str | None] = mapped_column(String(32))
    Days_Open__c: Mapped[int | None] = mapped_column(Integer)

    account: Mapped[Account | None] = relationship(back_populates="cases")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[str] = mapped_column(String(32))
    user_query: Mapped[str] = mapped_column(Text)
    masked_query: Mapped[str] = mapped_column(Text)
    topic: Mapped[str | None] = mapped_column(String(64))
    action_name: Mapped[str | None] = mapped_column(String(64))
    action_input: Mapped[str | None] = mapped_column(Text)
    action_output: Mapped[str | None] = mapped_column(Text)
    verification_status: Mapped[str | None] = mapped_column(String(32))
    verification_reasons: Mapped[str | None] = mapped_column(Text)
    final_response: Mapped[str | None] = mapped_column(Text)
    data_source: Mapped[str | None] = mapped_column(String(32))
    llm_used: Mapped[str | None] = mapped_column(String(64))
    latency_ms: Mapped[int | None] = mapped_column(Integer)
