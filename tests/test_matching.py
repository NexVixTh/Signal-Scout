import pytest
from fastapi import HTTPException

from app.models.tables import Decision, Investor, Startup
from app.services.draft_generator import generate_draft
from app.services.matching_engine import evaluate_match, fit_status


def make_startup():
    return Startup(
        name="Northstar",
        description="A payments platform for independent clinics.",
        industry="Financial services",
        subsector="Healthcare payments",
        stage="Seed",
        geography="India",
        business_model="SaaS",
    )


def test_scoring_is_deterministic_and_unknown_fields_reduce_coverage():
    claims = [
        {"criterion": "industry_subsector", "value": "Healthcare fintech", "assessment": "match", "verified": True},
        {"criterion": "funding_stage", "value": "Seed", "assessment": "mismatch", "verified": True},
    ]

    result = evaluate_match(make_startup(), claims)

    assert result == evaluate_match(make_startup(), claims)
    assert result.fit_score == 50.0
    assert result.evidence_coverage == 50.0
    assert len(result.matching_reasons) == 1
    assert len(result.mismatch_reasons) == 1
    assert len(result.unknown_fields) == 3
    assert fit_status(result.fit_score) == "Situational"


def test_only_verified_claims_affect_fit_score():
    claims = [
        {"criterion": "geography", "value": "India", "assessment": "match", "verified": False},
    ]

    result = evaluate_match(make_startup(), claims)

    assert result.fit_score == 0.0
    assert result.evidence_coverage == 0.0
    assert len(result.unknown_fields) == 5


def test_draft_generation_enforces_approval_gate():
    decision = Decision(match_id=1, decision="reject")
    startup = make_startup()
    investor = Investor(name="Example Capital", domain="example.com", domain_key="example.com")

    with pytest.raises(HTTPException) as error:
        generate_draft(decision, startup, investor, [])

    assert error.value.status_code == 400
