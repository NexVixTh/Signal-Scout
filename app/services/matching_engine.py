from dataclasses import dataclass
from typing import Iterable

from app.models.tables import Startup

CRITERIA_WEIGHTS = {
    "industry_subsector": 25,
    "funding_stage": 25,
    "geography": 20,
    "business_model": 15,
    "funding_size": 15,
}


@dataclass(frozen=True)
class MatchEvaluation:
    fit_score: float
    evidence_coverage: float
    matching_reasons: list[str]
    mismatch_reasons: list[str]
    unknown_fields: list[str]


def _value(claim, key: str):
    return claim.get(key) if isinstance(claim, dict) else getattr(claim, key, None)


def evaluate_match(startup: Startup, claims: Iterable) -> MatchEvaluation:
    verified = [claim for claim in claims if _value(claim, "verified") is True]
    matching: list[str] = []
    mismatching: list[str] = []
    unknown: list[str] = []
    known_weight = 0
    matching_weight = 0

    labels = {
        "industry_subsector": "Industry / subsector",
        "funding_stage": "Funding stage",
        "geography": "Geography",
        "business_model": "Business model",
        "funding_size": "Funding size",
    }
    for criterion, weight in CRITERIA_WEIGHTS.items():
        evidence = [
            claim for claim in verified
            if _value(claim, "criterion") == criterion
            and _value(claim, "assessment") in {"match", "mismatch"}
        ]
        if not evidence:
            unknown.append(labels[criterion])
            continue
        known_weight += weight
        # A conflicting set of claims is treated conservatively as a mismatch.
        has_mismatch = any(_value(claim, "assessment") == "mismatch" for claim in evidence)
        representative = next(
            (claim for claim in evidence if _value(claim, "assessment") == ("mismatch" if has_mismatch else "match")),
            evidence[0],
        )
        description = f'{labels[criterion]}: {_value(representative, "value")}'
        if has_mismatch:
            mismatching.append(description)
        else:
            matching.append(description)
            matching_weight += weight

    fit_score = round((matching_weight / known_weight) * 100, 1) if known_weight else 0.0
    coverage = round((known_weight / sum(CRITERIA_WEIGHTS.values())) * 100, 1)
    return MatchEvaluation(fit_score, coverage, matching, mismatching, unknown)


def fit_status(fit_score: float) -> str:
    if fit_score >= 70:
        return "Strong"
    if fit_score >= 40:
        return "Situational"
    return "Low"
