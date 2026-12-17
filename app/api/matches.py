import json

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlmodel import Session, select

from app.models.database import get_session
from app.models.schemas import ClaimRead, DecisionCreate, DraftUpdate, InvestorMatchRead
from app.models.tables import (
    Claim,
    Decision,
    IntroductionDraft,
    Investor,
    Match,
    ResearchRun,
    Source,
    Startup,
)
from app.services.draft_generator import generate_draft
from app.services.matching_engine import fit_status

router = APIRouter(tags=["investor intelligence"])


@router.get("/api/research/{run_id}/investors", response_model=list[InvestorMatchRead])
def list_run_investors(run_id: int, session: Session = Depends(get_session)):
    run = session.get(ResearchRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Research run not found")
    matches = session.exec(
        select(Match)
        .where(Match.research_run_id == run_id)
        .order_by(Match.fit_score.desc(), Match.evidence_coverage.desc())
    ).all()
    response = []
    for match in matches:
        investor = session.get(Investor, match.investor_id)
        claims = session.exec(
            select(Claim).where(
                Claim.research_run_id == run_id,
                Claim.investor_id == match.investor_id,
                Claim.verified.is_(True),
            )
        ).all()
        claim_reads = []
        for claim in claims:
            source = session.get(Source, claim.source_id)
            if source:
                claim_reads.append(
                    ClaimRead(
                        criterion=claim.criterion,
                        value=claim.value,
                        assessment=claim.assessment,
                        supporting_text=claim.supporting_text,
                        confidence=claim.confidence,
                        source_url=source.url,
                        retrieved_at=source.retrieved_at,
                    )
                )
        decision = session.exec(
            select(Decision).where(Decision.match_id == match.id).order_by(Decision.created_at.desc())
        ).first()
        response.append(
            InvestorMatchRead(
                match_id=match.id,
                investor_id=investor.id,
                investor_name=investor.name,
                domain=investor.domain,
                fit_score=match.fit_score,
                evidence_coverage=match.evidence_coverage,
                fit_status=fit_status(match.fit_score),
                matching_reasons=json.loads(match.matching_reasons_json),
                mismatch_reasons=json.loads(match.mismatch_reasons_json),
                unknown_fields=json.loads(match.unknown_fields_json),
                claims=claim_reads,
                decision=decision.decision if decision else None,
                decision_id=decision.id if decision else None,
            )
        )
    return response


@router.post("/api/matches/{match_id}/decision", status_code=201)
def create_decision(
    match_id: int,
    payload: DecisionCreate,
    session: Session = Depends(get_session),
):
    match = session.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Investor match not found")
    decision = Decision(
        match_id=match_id,
        decision=payload.decision,
        founder_notes=payload.founder_notes,
    )
    session.add(decision)
    session.commit()
    session.refresh(decision)
    return decision


@router.post("/api/decisions/{decision_id}/draft")
def create_or_update_draft(
    decision_id: int,
    payload: DraftUpdate | None = Body(default=None),
    session: Session = Depends(get_session),
):
    decision = session.get(Decision, decision_id)
    if decision is None:
        raise HTTPException(status_code=404, detail="Founder decision not found")
    if decision.decision != "approve":
        raise HTTPException(status_code=400, detail="An approved decision is required to create a draft")

    match = session.get(Match, decision.match_id)
    startup = session.get(Startup, match.startup_id) if match else None
    investor = session.get(Investor, match.investor_id) if match else None
    if match is None or startup is None or investor is None:
        raise HTTPException(status_code=404, detail="The approved investor match is no longer available")

    draft = session.exec(
        select(IntroductionDraft).where(IntroductionDraft.decision_id == decision_id)
    ).first()
    if payload is None and draft is None:
        claims = session.exec(
            select(Claim).where(
                Claim.research_run_id == match.research_run_id,
                Claim.investor_id == investor.id,
                Claim.verified.is_(True),
            )
        ).all()
        subject, body = generate_draft(decision, startup, investor, claims)
        draft = IntroductionDraft(decision_id=decision_id, subject=subject, body=body)
        session.add(draft)
    elif payload is not None:
        if draft is None:
            draft = IntroductionDraft(
                decision_id=decision_id,
                subject=payload.subject,
                body=payload.body,
            )
            session.add(draft)
        else:
            draft.subject = payload.subject
            draft.body = payload.body
    session.commit()
    session.refresh(draft)
    return draft
