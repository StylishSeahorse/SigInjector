"""
Data models for SigForge.

Core entities:
  - User: a person who sends email (synced from Google Workspace / Azure AD / manual)
  - SignatureTemplate: an HTML signature with merge tags like {{full_name}}
  - Rule: assigns a template to users by domain, department, or individual email
  - SendLog: audit trail of every outbound message we signed
"""

import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean,
    Enum, ForeignKey, JSON, UniqueConstraint
)
from sqlalchemy.orm import relationship
from app.database import Base


class RuleType(str, enum.Enum):
    DOMAIN = "domain"           # match sender email domain
    DEPARTMENT = "department"   # match a directory department field
    INDIVIDUAL = "individual"   # match exact sender email
    DEFAULT = "default"         # fallback when nothing else matches


class SendStatus(str, enum.Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), default="")
    department = Column(String(128), default="")
    title = Column(String(128), default="")       # job title
    company = Column(String(128), default="")
    phone = Column(String(64), default="")
    mobile = Column(String(64), default="")
    website = Column(String(255), default="")
    linkedin = Column(String(255), default="")
    twitter = Column(String(255), default="")
    address = Column(Text, default="")
    avatar_url = Column(String(512), default="")
    # Extra merge fields as JSON (e.g. {"calendly": "https://...", "banner": "..."})
    extra_fields = Column(JSON, default=dict)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    rules = relationship("Rule", back_populates="user")


class SignatureTemplate(Base):
    __tablename__ = "signature_templates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)          # e.g. "Sales — Verbose"
    html_content = Column(Text, nullable=False)          # HTML with {{merge_tags}}
    is_active = Column(Boolean, default=True)
    version = Column(Integer, default=1)                 # bump on every edit
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    rules = relationship("Rule", back_populates="template")


class Rule(Base):
    __tablename__ = "rules"
    __table_args__ = (
        UniqueConstraint("user_id", "priority", name="uq_user_priority"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)   # for INDIVIDUAL rules
    rule_type = Column(Enum(RuleType), nullable=False)
    match_value = Column(String(255), default="")        # domain string, department name, or email
    template_id = Column(Integer, ForeignKey("signature_templates.id"), nullable=False)
    priority = Column(Integer, default=100)              # lower number = higher priority
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="rules")
    template = relationship("SignatureTemplate")


class SendLog(Base):
    __tablename__ = "send_log"

    id = Column(Integer, primary_key=True, index=True)
    from_email = Column(String(255), nullable=False)
    to_emails = Column(Text, nullable=False)             # JSON array as string
    subject = Column(String(999), default="")
    template_id = Column(Integer, ForeignKey("signature_templates.id"), nullable=True)
    rule_id = Column(Integer, ForeignKey("rules.id"), nullable=True)
    status = Column(Enum(SendStatus), default=SendStatus.PENDING)
    smtp2go_message_id = Column(String(128), default="")
    error_message = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)