from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class StartupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=10, max_length=4000)
    industry: str = Field(min_length=1, max_length=100)
    subsector: str = Field(min_length=1, max_length=120)
    stage: str = Field(min_length=1, max_length=80)
    geography: str = Field(default="India", max_length=120)
    business_model: str = Field(min_length=1, max_length=240)
    target_raise: Optional[str] = Field(default=None, max_length=120)
    traction: str = Field(default="", max_length=4000)
    website_url: Optional[HttpUrl] = None


class StartupRead(StartupCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class ResearchStarted(BaseModel):
    run_id: int
    status: str


class DecisionCreate(BaseModel):
    decision: Literal["approve", "reject", "needs_more_research"]
    founder_notes: str = Field(default="", max_length=4000)


class DraftUpdate(BaseModel):
    subject: str = Field(min_length=1, max_length=240)
    body: str = Field(min_length=1, max_length=8000)


class ExtractedClaim(BaseModel):
    source_url: str = Field(min_length=8, max_length=2048)
    criterion: Literal[
        "industry_subsector", "funding_stage", "geography", "business_model", "funding_size"
    ]
    value: str = Field(min_length=1, max_length=500)
    assessment: Literal["match", "mismatch", "unknown"]
    supporting_text: str = Field(min_length=1, max_length=2000)
    confidence: float = Field(ge=0, le=1)


class ExtractionResult(BaseModel):
    claims: list[ExtractedClaim] = Field(default_factory=list)


class ClaimRead(BaseModel):
    criterion: str
    value: str
    assessment: str
    supporting_text: str
    confidence: float
    source_url: str
    retrieved_at: datetime


class InvestorMatchRead(BaseModel):
    match_id: int
    investor_id: int
    investor_name: str
    domain: str
    fit_score: float
    evidence_coverage: float
    fit_status: str
    matching_reasons: list[str]
    mismatch_reasons: list[str]
    unknown_fields: list[str]
    claims: list[ClaimRead]
    decision: Optional[str] = None
    decision_id: Optional[int] = None


class SourceRead(BaseModel):
    title: str
    url: str
    retrieved_at: datetime
    cache_hit: bool
    retrieval_status: str


class ResearchEventRead(BaseModel):
    id: int
    stage: str
    severity: str
    message: str
    source_url: Optional[str] = None
    created_at: datetime


class ResearchStatusRead(BaseModel):
    run_id: int
    startup_id: int
    status: str
    current_step: str
    progress_step: int
    queries: list[str]
    sources: list[SourceRead]
    events: list[ResearchEventRead]
    error_message: Optional[str] = None
