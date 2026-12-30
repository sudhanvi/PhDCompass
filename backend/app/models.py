from datetime import date, datetime, timezone
import enum
from typing import Any
from sqlalchemy import String, Text, Date, DateTime, ForeignKey, Enum, Index, JSON, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

class RecruitmentStatus(str, enum.Enum):
    actively_recruiting = "actively_recruiting"
    welcomes_enquiries = "welcomes_enquiries"
    advertised_position = "advertised_position"
    not_currently_recruiting = "not_currently_recruiting"
    unknown = "unknown"

class FundingType(str, enum.Enum):
    fully_funded = "fully_funded"
    partially_funded = "partially_funded"
    self_funded = "self_funded"
    varies = "varies"
    unknown = "unknown"

class Confidence(str, enum.Enum):
    high = "high"
    medium = "medium"
    low = "low"

class Institution(Base):
    __tablename__ = "institutions"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(250), index=True)
    country: Mapped[str] = mapped_column(String(100), index=True)
    website_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    people = relationship("Professor", back_populates="institution")

class Professor(Base):
    __tablename__ = "professors"
    __table_args__ = (Index("ix_professor_name_country", "full_name", "country"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(250), index=True)
    title: Mapped[str | None] = mapped_column(String(100), nullable=True)
    institution_id: Mapped[int | None] = mapped_column(ForeignKey("institutions.id"), nullable=True)
    department: Mapped[str | None] = mapped_column(String(250), nullable=True)
    country: Mapped[str] = mapped_column(String(100), index=True)
    profile_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    public_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    research_areas: Mapped[str] = mapped_column(Text, default="")
    recruitment_status: Mapped[RecruitmentStatus] = mapped_column(
        Enum(RecruitmentStatus), default=RecruitmentStatus.unknown, index=True
    )
    funding_type: Mapped[FundingType] = mapped_column(Enum(FundingType), default=FundingType.unknown)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    institution = relationship("Institution", back_populates="people")
    evidence = relationship("Evidence", back_populates="professor", cascade="all, delete-orphan")

class Researcher(Base):
    """Persisted OpenAlex researcher discovery records; not a claim of PhD supervision."""
    __tablename__ = "researchers"
    id: Mapped[int] = mapped_column(primary_key=True)
    openalex_id: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(250), index=True)
    orcid: Mapped[str | None] = mapped_column(String(100), nullable=True)
    country_code: Mapped[str | None] = mapped_column(String(2), index=True, nullable=True)
    institutions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    research_topics: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    works_count: Mapped[int] = mapped_column(Integer, default=0)
    cited_by_count: Mapped[int] = mapped_column(Integer, default=0)
    profile_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source: Mapped[str] = mapped_column(String(50), default="OpenAlex")
    recruitment_status: Mapped[RecruitmentStatus] = mapped_column(
        Enum(RecruitmentStatus), default=RecruitmentStatus.unknown, index=True
    )
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class Opportunity(Base):
    __tablename__ = "opportunities"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    institution_name: Mapped[str] = mapped_column(String(250), index=True)
    country: Mapped[str] = mapped_column(String(100), index=True)
    opportunity_type: Mapped[str] = mapped_column(String(50), default="phd")
    funding_type: Mapped[FundingType] = mapped_column(Enum(FundingType), default=FundingType.unknown)
    application_url: Mapped[str] = mapped_column(String(1000))
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="open", index=True)
    evidence = relationship("Evidence", back_populates="opportunity", cascade="all, delete-orphan")

class Evidence(Base):
    __tablename__ = "evidence"
    id: Mapped[int] = mapped_column(primary_key=True)
    professor_id: Mapped[int | None] = mapped_column(ForeignKey("professors.id"), nullable=True)
    opportunity_id: Mapped[int | None] = mapped_column(ForeignKey("opportunities.id"), nullable=True)
    source_url: Mapped[str] = mapped_column(String(1500))
    source_title: Mapped[str] = mapped_column(String(500))
    source_type: Mapped[str] = mapped_column(String(50), default="official_university")
    claim: Mapped[str] = mapped_column(Text)
    confidence: Mapped[Confidence] = mapped_column(Enum(Confidence), default=Confidence.low)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    verification_notes: Mapped[str] = mapped_column(Text, default="")
    professor = relationship("Evidence", back_populates="professor")
    opportunity = relationship("Opportunity", back_populates="evidence")
