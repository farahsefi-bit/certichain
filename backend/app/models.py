import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String)  # student | university | company | admin
    display_name: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class University(Base):
    __tablename__ = "universities"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), unique=True)
    name: Mapped[str] = mapped_column(String)
    eth_address: Mapped[str] = mapped_column(String)
    enc_private_key: Mapped[str] = mapped_column(Text)
    user: Mapped[User] = relationship()


class Diploma(Base):
    __tablename__ = "diplomas"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    issuer_id: Mapped[str] = mapped_column(ForeignKey("universities.id"))
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    payload_json: Mapped[str] = mapped_column(Text)
    tx_hash: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="ISSUED")  # ISSUED | REVOKED
    searchable: Mapped[bool] = mapped_column(Boolean, default=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    skills_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    issuer: Mapped[University] = relationship()


class ShareToken(Base):
    __tablename__ = "share_tokens"
    token: Mapped[str] = mapped_column(String, primary_key=True)
    diploma_id: Mapped[str] = mapped_column(ForeignKey("diplomas.id"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)