from datetime import datetime, timedelta, timezone
import logging
from collections.abc import Callable
from typing import Any

from sqlmodel import Session, select

from app.config import settings
from app.models.tables import ResearchRun, Source, Startup, utc_now
from app.services.investor_discovery import get_or_create_investor
from app.services.page_reader import normalize_url, read_page, validate_public_url

logger = logging.getLogger(__name__)


def deduplicate_results(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: dict[str, dict[str, Any]] = {}
    for result in results:
        url = result.get("url")
        if not url:
            continue
        try:
            normalized = normalize_url(url)
        except ValueError:
            logger.warning("Skipping malformed search result URL")
            continue
        if normalized not in unique:
            unique[normalized] = {**result, "url": normalized, "normalized_url": normalized}
    return list(unique.values())


def _cached_source(session: Session, normalized_url: str) -> Source | None:
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    candidates = session.exec(
        select(Source)
        .where(
            Source.normalized_url == normalized_url,
            Source.retrieval_status == "success",
            Source.retrieved_at >= cutoff,
        )
        .order_by(Source.retrieved_at.desc())
    ).all()
    return candidates[0] if candidates else None


def _tavily_search(query: str, country: str) -> list[dict[str, Any]]:
    if not settings.tavily_api_key:
        raise RuntimeError("TAVILY_API_KEY is required to run live research")
    from tavily import TavilyClient

    client = TavilyClient(api_key=settings.tavily_api_key)
    response = client.search(
        query=query,
        search_depth="basic",
        max_results=5,
        include_raw_content="markdown",
        country=country.lower(),
    )
    return response.get("results", [])


def search_query(
    session: Session,
    run: ResearchRun,
    query: str,
    progress_callback: Callable[[str, str, str | None], None] | None = None,
) -> tuple[list[Source], list[str]]:
    sources: list[Source] = []
    errors: list[str] = []
    try:
        startup = session.get(Startup, run.startup_id)
        country = startup.geography if startup and startup.geography else "India"
        results = deduplicate_results(_tavily_search(query, country))
    except Exception as exc:
        logger.error("Search query failed: %s", exc)
        return sources, [f"Search failed: {exc}"]

    for result_index, result in enumerate(results, start=1):
        url = result["url"]
        try:
            if progress_callback:
                progress_callback(
                    "retrieve",
                    f"Reading source {result_index}/{len(results)}: {result.get('title') or urlsplit_domain(url)}",
                    url,
                )
            safe_url = validate_public_url(url)
            normalized = normalize_url(safe_url)
            already_added = session.exec(
                select(Source).where(
                    Source.research_run_id == run.id,
                    Source.normalized_url == normalized,
                    Source.retrieval_status == "success",
                )
            ).first()
            if already_added:
                sources.append(already_added)
                continue
            cached = _cached_source(session, normalized)
            if cached:
                text = cached.extracted_text
                cache_hit = True
                if progress_callback:
                    progress_callback(
                        "cache",
                        "Reused source text retrieved within the last 7 days.",
                        safe_url,
                    )
            else:
                raw_content = result.get("raw_content") or result.get("content") or ""
                if len(raw_content.strip()) < 300 and progress_callback:
                    progress_callback(
                        "retrieve",
                        "Search snippet is short; requesting readable page text from Jina Reader.",
                        safe_url,
                    )
                text = read_page(safe_url, raw_content)
                cache_hit = False
                if progress_callback:
                    progress_callback(
                        "retrieve",
                        f"Fetched {len(text):,} characters of source text.",
                        safe_url,
                    )
            if not text.strip():
                raise ValueError("Source returned no readable text")
            investor = get_or_create_investor(
                session, safe_url, result.get("title") or urlsplit_domain(safe_url)
            )
            source = Source(
                research_run_id=run.id,
                investor_id=investor.id,
                url=safe_url,
                normalized_url=normalized,
                title=(result.get("title") or investor.name)[:500],
                extracted_text=text[: settings.max_source_chars],
                retrieval_status="success",
                cache_hit=cache_hit,
                retrieved_at=utc_now(),
            )
            session.add(source)
            session.flush()
            sources.append(source)
        except Exception as exc:
            logger.exception("Could not retrieve or store research source")
            errors.append(f"{url}: {exc}")
    return sources, errors


def urlsplit_domain(url: str) -> str:
    from urllib.parse import urlsplit

    return urlsplit(url).hostname or "Investor website"
