import json
import logging

from sqlmodel import Session, select

from app.config import settings
from app.models.database import engine
from app.models.schemas import ExtractedClaim
from app.models.tables import Claim, Investor, Match, ResearchEvent, ResearchRun, Source, Startup, utc_now
from app.services.evidence_extractor import extract_claims
from app.services.evidence_validator import verify_claim_source
from app.services.matching_engine import evaluate_match
from app.services.query_generator import generate_queries
from app.services.web_search import search_query

logger = logging.getLogger(__name__)


def _record_event(
    session: Session,
    run: ResearchRun,
    stage: str,
    message: str,
    *,
    severity: str = "info",
    source_url: str | None = None,
) -> None:
    session.add(
        ResearchEvent(
            research_run_id=run.id,
            stage=stage,
            severity=severity,
            message=message,
            source_url=source_url,
        )
    )
    session.commit()


def run_research(run_id: int) -> None:
    with Session(engine) as session:
        run = session.get(ResearchRun, run_id)
        if run is None:
            logger.error("Research run %s no longer exists", run_id)
            return
        startup = session.get(Startup, run.startup_id)
        if startup is None:
            run.status = "failed"
            run.error_message = "Startup profile no longer exists"
            session.commit()
            return

        errors: list[str] = []
        successful_queries = 0
        attempted_sources: set[int] = set()
        discovered: dict[int, list[Claim]] = {}
        try:
            queries = generate_queries(startup)
            run.queries_json = json.dumps(queries)
            run.status = "running"
            run.current_step = "Searching public investor sources"
            session.add(run)
            session.commit()
            _record_event(
                session,
                run,
                "started",
                f"Research started for {startup.name}. Generated {len(queries)} targeted queries for {startup.geography}.",
            )

            for index, query in enumerate(queries, start=1):
                run.current_step = f"Searching query {index} of {len(queries)}"
                run.progress_step = index - 1
                session.add(run)
                session.commit()
                _record_event(
                    session,
                    run,
                    "search",
                    f"Search {index}/{len(queries)} started: {query}",
                )
                def report_search_progress(
                    stage: str,
                    message: str,
                    source_url: str | None,
                    *,
                    current_index=index,
                ) -> None:
                    run.current_step = f"{message} (query {current_index}/{len(queries)})"
                    session.add(run)
                    session.commit()
                    _record_event(
                        session,
                        run,
                        stage,
                        message,
                        source_url=source_url,
                    )

                sources, query_errors = search_query(
                    session,
                    run,
                    query,
                    progress_callback=report_search_progress,
                )
                errors.extend(query_errors)
                if sources or not query_errors:
                    successful_queries += 1
                session.commit()
                _record_event(
                    session,
                    run,
                    "search",
                    f"Search {index}/{len(queries)} complete. {len(sources)} usable source page(s) found.",
                )
                for query_error in query_errors:
                    _record_event(
                        session,
                        run,
                        "search",
                        query_error,
                        severity="warning",
                    )
                for source_index, source in enumerate(sources, start=1):
                    run.current_step = f"Preparing source {source_index} of {len(sources)} for evidence extraction"
                    session.add(run)
                    session.commit()
                    claims_for_investor = discovered.setdefault(source.investor_id, [])
                    if source.id in attempted_sources:
                        continue
                    attempted_sources.add(source.id)
                    _record_event(
                        session,
                        run,
                        "extract",
                        f"Preparing up to {min(len(source.extracted_text), settings.extraction_max_input_chars):,} source characters for structured claim extraction.",
                        source_url=source.url,
                    )
                    active_provider = "configured provider"

                    def report_provider_status(message: str, *, current_source=source) -> None:
                        nonlocal active_provider
                        if message and not message.startswith("Extraction provider order:"):
                            active_provider = message.split(" ", 1)[0]
                        run.current_step = message[:240]
                        session.add(run)
                        session.commit()
                        _record_event(
                            session,
                            run,
                            "extract",
                            message,
                            severity="warning" if "failed" in message.lower() or "retrying" in message.lower() else "info",
                            source_url=current_source.url,
                        )

                    def report_model_progress(characters: int, *, current_source=source) -> None:
                        run.current_step = (
                            f"{active_provider} is generating claims for source {current_source.id} "
                            f"({characters:,} response characters)"
                        )
                        session.add(run)
                        session.commit()
                        _record_event(
                            session,
                            run,
                            "extract",
                            f"{active_provider} is still generating the structured response ({characters:,} characters received).",
                            source_url=current_source.url,
                        )

                    try:
                        extraction = extract_claims(
                            source,
                            startup,
                            on_progress=report_model_progress,
                            on_provider_status=report_provider_status,
                        )
                        verified_count = 0
                        rejected_count = 0
                        for extracted in extraction.claims:
                            if not verify_claim_source(extracted, source.url, source):
                                logger.warning("Rejected unverified claim for source %s", source.id)
                                rejected_count += 1
                                continue
                            claim = Claim(
                                research_run_id=run.id,
                                investor_id=source.investor_id,
                                source_id=source.id,
                                criterion=extracted.criterion,
                                value=extracted.value,
                                assessment=extracted.assessment,
                                supporting_text=extracted.supporting_text,
                                confidence=extracted.confidence,
                                verified=True,
                            )
                            session.add(claim)
                            session.flush()
                            claims_for_investor.append(claim)
                            verified_count += 1
                        session.commit()
                        _record_event(
                            session,
                            run,
                            "verify",
                            f"Evidence check complete: {verified_count} claim(s) verified against verbatim source text; {rejected_count} rejected.",
                            severity="warning" if rejected_count else "info",
                            source_url=source.url,
                        )
                    except Exception as exc:
                        if isinstance(exc, TimeoutError):
                            logger.warning("Claim extraction timed out for source %s: %s", source.id, exc)
                        else:
                            logger.exception("Claim extraction failed for source %s", source.id)
                        error_message = f"{source.url}: extraction failed ({type(exc).__name__}: {exc})"
                        errors.append(error_message)
                        _record_event(
                            session,
                            run,
                            "extract",
                            f"Extraction failed ({type(exc).__name__}): {exc}. Search will continue with the next source.",
                            severity="error",
                            source_url=source.url,
                        )
                run.progress_step = index
                session.add(run)
                session.commit()

            if successful_queries == 0:
                run.status = "failed"
                run.current_step = "Research failed"
                run.error_message = "\n".join(errors) or "All search queries failed"
                run.completed_at = utc_now()
                session.add(run)
                session.commit()
                _record_event(session, run, "failed", run.error_message, severity="error")
                return

            run.current_step = "Scoring investor matches"
            run.progress_step = len(queries)
            session.add(run)
            session.commit()
            _record_event(
                session,
                run,
                "matching",
                f"Scoring verified evidence for {len(discovered)} discovered investor(s).",
            )
            for investor_id, claims in discovered.items():
                evaluation = evaluate_match(startup, claims)
                investor = session.get(Investor, investor_id)
                session.add(
                    Match(
                        research_run_id=run.id,
                        startup_id=startup.id,
                        investor_id=investor_id,
                        fit_score=evaluation.fit_score,
                        evidence_coverage=evaluation.evidence_coverage,
                        matching_reasons_json=json.dumps(evaluation.matching_reasons),
                        mismatch_reasons_json=json.dumps(evaluation.mismatch_reasons),
                        unknown_fields_json=json.dumps(evaluation.unknown_fields),
                    )
                )
                _record_event(
                    session,
                    run,
                    "matching",
                    f"{investor.name if investor else 'Investor'} scored: fit {evaluation.fit_score:.1f}%, evidence coverage {evaluation.evidence_coverage:.1f}%.",
                )
            run.status = "completed"
            run.current_step = "Research complete"
            run.completed_at = utc_now()
            run.error_message = "\n".join(errors) if errors else None
            session.add(run)
            session.commit()
            _record_event(
                session,
                run,
                "completed",
                f"Research complete. {len(discovered)} investor(s) scored across {len(queries)} queries.",
                severity="warning" if errors else "info",
            )
        except Exception as exc:
            logger.exception("Research run %s failed", run_id)
            run.status = "failed"
            run.current_step = "Research failed"
            run.error_message = str(exc)
            run.completed_at = utc_now()
            session.add(run)
            session.commit()
            _record_event(
                session,
                run,
                "failed",
                f"Research run failed ({type(exc).__name__}): {exc}",
                severity="error",
            )
