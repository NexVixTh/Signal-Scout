import socket
import sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.services.page_reader import normalize_url, validate_public_url
from app.models.tables import Investor, ResearchRun, Source, Startup
from app.services.query_generator import generate_queries
from app.services.web_search import _cached_source, _tavily_search, deduplicate_results


def test_normalized_urls_deduplicate_tracking_and_fragments():
    results = [
        {"url": "https://Example.com/investment-thesis/?utm_source=feed#team", "title": "Thesis"},
        {"url": "https://example.com/investment-thesis", "title": "Duplicate"},
        {"url": "https://example.com/portfolio/", "title": "Portfolio"},
    ]

    unique = deduplicate_results(results)

    assert len(unique) == 2
    assert unique[0]["url"] == "https://example.com/investment-thesis"
    assert normalize_url("https://Example.com/?x=1") == "https://example.com/"
    assert normalize_url("https://[2001:db8::1]/path") == "https://[2001:db8::1]/path"


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/admin",
        "http://localhost/",
        "file:///etc/passwd",
        "https://user:password@example.com/",
    ],
)
def test_ssrf_validation_rejects_non_public_or_invalid_urls(url):
    with pytest.raises(ValueError):
        validate_public_url(url)


def test_ssrf_validation_rejects_hostname_resolving_to_private_ip(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *_args, **_kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.8", 443))],
    )

    with pytest.raises(ValueError, match="Private"):
        validate_public_url("https://investor.example/thesis")


def test_source_cache_reuses_only_recent_successful_records():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        startup = Startup(
            name="Northstar",
            description="Payments for clinics.",
            industry="Finance",
            subsector="Payments",
            stage="Seed",
            business_model="SaaS",
        )
        investor = Investor(name="Example", domain="example.com", domain_key="example.com")
        session.add(startup)
        session.add(investor)
        session.flush()
        run = ResearchRun(startup_id=startup.id)
        session.add(run)
        session.flush()
        recent = Source(
            research_run_id=run.id,
            investor_id=investor.id,
            url="https://example.com/thesis",
            normalized_url="https://example.com/thesis",
            title="Thesis",
            extracted_text="Investor thesis text",
            retrieval_status="success",
            retrieved_at=datetime.now(timezone.utc),
        )
        stale = Source(
            research_run_id=run.id,
            investor_id=investor.id,
            url="https://example.com/thesis",
            normalized_url="https://example.com/thesis",
            title="Old thesis",
            extracted_text="Old text",
            retrieval_status="success",
            retrieved_at=datetime.now(timezone.utc) - timedelta(days=8),
        )
        session.add(recent)
        session.add(stale)
        session.commit()

        assert _cached_source(session, "https://example.com/thesis").id == recent.id
        recent.retrieval_status = "failed"
        session.add(recent)
        session.commit()
        assert _cached_source(session, "https://example.com/thesis") is None
    engine.dispose()


def test_query_generator_uses_the_selected_country():
    startup = Startup(
        name="Northstar",
        description="A finance platform.",
        industry="Financial services",
        subsector="Payments",
        stage="Seed",
        geography="Germany",
        business_model="SaaS",
    )

    queries = generate_queries(startup)

    assert len(queries) == 6
    assert all("Germany" in query for query in queries)


def test_tavily_search_uses_the_selected_country(monkeypatch):
    observed = {}

    class FakeTavilyClient:
        def __init__(self, api_key):
            assert api_key == "test-key"

        def search(self, **kwargs):
            observed.update(kwargs)
            return {"results": []}

    monkeypatch.setattr("app.services.web_search.settings.tavily_api_key", "test-key")
    monkeypatch.setitem(sys.modules, "tavily", SimpleNamespace(TavilyClient=FakeTavilyClient))

    assert _tavily_search("German seed investors", "Germany") == []
    assert observed == {
        "query": "German seed investors",
        "search_depth": "basic",
        "max_results": 5,
        "include_raw_content": "markdown",
        "country": "germany",
    }
