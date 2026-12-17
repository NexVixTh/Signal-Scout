from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Column, DateTime, Index, Text, UniqueConstraint
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Startup(SQLModel, table=True):
    __tablename__ = "startups"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    description: str = Field(sa_type=Text)
    industry: str = Field(index=True)
    subsector: str
    stage: str = Field(index=True)
    geography: str = Field(default="India")
    business_model: str
    target_raise: Optional[str] = None
    traction: str = Field(default="", sa_type=Text)
    website_url: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now, sa_type=DateTime(timezone=True))


class ResearchRun(SQLModel, table=True):
    __tablename__ = "research_runs"

    id: Optional[int] = Field(default=None, primary_key=True)
    startup_id: int = Field(foreign_key="startups.id", index=True)
    status: str = Field(default="queued", index=True)
    queries_json: str = Field(default="[]", sa_type=Text)
    current_step: str = Field(default="Queued")
    progress_step: int = Field(default=0)
    error_message: Optional[str] = Field(default=None, sa_type=Text)
    created_at: datetime = Field(default_factory=utc_now, sa_type=DateTime(timezone=True))
    completed_at: Optional[datetime] = Field(default=None, sa_type=DateTime(timezone=True))


class ResearchEvent(SQLModel, table=True):
    __tablename__ = "research_events"

    id: Optional[int] = Field(default=None, primary_key=True)
    research_run_id: int = Field(foreign_key="research_runs.id", index=True)
    stage: str = Field(index=True)
    severity: str = Field(default="info", index=True)
    message: str = Field(sa_type=Text)
    source_url: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now, sa_type=DateTime(timezone=True))


class Investor(SQLModel, table=True):
    __tablename__ = "investors"
    __table_args__ = (UniqueConstraint("domain_key", name="uq_investor_domain_key"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    domain: str = Field(index=True)
    domain_key: str = Field(index=True)
    created_at: datetime = Field(default_factory=utc_now, sa_type=DateTime(timezone=True))


class Source(SQLModel, table=True):
    __tablename__ = "sources"
    __table_args__ = (
        Index("ix_sources_normalized_retrieved", "normalized_url", "retrieved_at"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    research_run_id: int = Field(foreign_key="research_runs.id", index=True)
    investor_id: int = Field(foreign_key="investors.id", index=True)
    url: str
    normalized_url: str = Field(index=True)
    title: str
    extracted_text: str = Field(default="", sa_type=Text)
    retrieval_status: str = Field(default="success", index=True)
    cache_hit: bool = Field(default=False)
    retrieved_at: datetime = Field(default_factory=utc_now, sa_type=DateTime(timezone=True))


class Claim(SQLModel, table=True):
    __tablename__ = "claims"

    id: Optional[int] = Field(default=None, primary_key=True)
    research_run_id: int = Field(foreign_key="research_runs.id", index=True)
    investor_id: int = Field(foreign_key="investors.id", index=True)
    source_id: int = Field(foreign_key="sources.id", index=True)
    criterion: str = Field(index=True)
    value: str = Field(sa_type=Text)
    assessment: str = Field(index=True)
    supporting_text: str = Field(sa_type=Text)
    confidence: float = Field(default=0.0)
    verified: bool = Field(default=False, index=True)


class Match(SQLModel, table=True):
    __tablename__ = "matches"
    __table_args__ = (UniqueConstraint("research_run_id", "investor_id", name="uq_match_run_investor"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    research_run_id: int = Field(foreign_key="research_runs.id", index=True)
    startup_id: int = Field(foreign_key="startups.id", index=True)
    investor_id: int = Field(foreign_key="investors.id", index=True)
    fit_score: float = Field(default=0.0, index=True)
    evidence_coverage: float = Field(default=0.0)
    matching_reasons_json: str = Field(default="[]", sa_type=Text)
    mismatch_reasons_json: str = Field(default="[]", sa_type=Text)
    unknown_fields_json: str = Field(default="[]", sa_type=Text)


class Decision(SQLModel, table=True):
    __tablename__ = "decisions"

    id: Optional[int] = Field(default=None, primary_key=True)
    match_id: int = Field(foreign_key="matches.id", index=True)
    decision: str = Field(index=True)
    founder_notes: str = Field(default="", sa_type=Text)
    created_at: datetime = Field(default_factory=utc_now, sa_type=DateTime(timezone=True))


class IntroductionDraft(SQLModel, table=True):
    __tablename__ = "introduction_drafts"

    id: Optional[int] = Field(default=None, primary_key=True)
    decision_id: int = Field(foreign_key="decisions.id", index=True)
    subject: str
    body: str = Field(sa_type=Text)
    updated_at: datetime = Field(default_factory=utc_now, sa_type=DateTime(timezone=True))
