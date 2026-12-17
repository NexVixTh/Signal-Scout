import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine, select

from app.main import app
from app.models.database import create_db_and_tables, get_session
from app.models.tables import Investor, Match, ResearchEvent, ResearchRun, Source, Startup


@pytest.fixture
def api_client(monkeypatch):
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(test_engine)

    def override_session():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    monkeypatch.setattr("app.main.create_db_and_tables", lambda: None)
    monkeypatch.setattr("app.services.research_pipeline.engine", test_engine)
    monkeypatch.setattr("app.config.settings.tavily_api_key", "")
    with TestClient(app) as client:
        yield client, test_engine
    app.dependency_overrides.clear()
    test_engine.dispose()


def test_root_serves_terminal(api_client):
    client, _ = api_client

    response = client.get("/")

    assert response.status_code == 200
    assert "SignalScout" in response.text


def test_draft_endpoint_rejects_non_approved_decision(api_client):
    client, test_engine = api_client
    startup_response = client.post(
        "/api/startups",
        json={
            "name": "Northstar",
            "description": "A payments platform for independent clinics.",
            "industry": "Financial services",
            "subsector": "Healthcare payments",
            "stage": "Seed",
            "geography": "India",
            "business_model": "SaaS",
            "target_raise": None,
            "traction": "",
            "website_url": None,
        },
    )
    assert startup_response.status_code == 201
    startup_id = startup_response.json()["id"]

    with Session(test_engine) as session:
        run = ResearchRun(startup_id=startup_id, status="completed")
        investor = Investor(name="Example Capital", domain="example.com", domain_key="example.com")
        session.add(run)
        session.add(investor)
        session.flush()
        match = Match(
            research_run_id=run.id,
            startup_id=startup_id,
            investor_id=investor.id,
        )
        session.add(match)
        session.commit()
        match_id = match.id

    rejected = client.post(
        f"/api/matches/{match_id}/decision",
        json={"decision": "reject", "founder_notes": "Not aligned."},
    )
    assert rejected.status_code == 201
    rejected_draft = client.post(f"/api/decisions/{rejected.json()['id']}/draft")
    assert rejected_draft.status_code == 400

    approved = client.post(
        f"/api/matches/{match_id}/decision",
        json={"decision": "approve", "founder_notes": "Relevant portfolio."},
    )
    assert approved.status_code == 201
    approved_draft = client.post(f"/api/decisions/{approved.json()['id']}/draft")
    assert approved_draft.status_code == 200
    assert approved_draft.json()["subject"].startswith("Northstar")


def test_research_run_persists_six_queries_and_surfaces_missing_search_config(api_client):
    client, _ = api_client
    startup_response = client.post(
        "/api/startups",
        json={
            "name": "Northstar",
            "description": "Payments and follow-up tools for independent clinics.",
            "industry": "Financial services",
            "subsector": "Healthcare payments",
            "stage": "Seed",
            "geography": "India",
            "business_model": "SaaS",
            "target_raise": "₹8 crore",
            "traction": "20 pilot clinics",
            "website_url": None,
        },
    )
    startup_id = startup_response.json()["id"]

    started = client.post(f"/api/research/{startup_id}")

    assert started.status_code == 202
    status = client.get(f"/api/research/{started.json()['run_id']}")
    assert status.status_code == 200
    assert status.json()["status"] == "failed"
    assert len(status.json()["queries"]) == 6
    assert "TAVILY_API_KEY" in status.json()["error_message"]
    assert status.json()["events"]
    assert any("Research started" in event["message"] for event in status.json()["events"])
    assert any(event["stage"] == "queued" for event in status.json()["events"])


def test_startup_marks_background_runs_interrupted_by_server_restart(api_client, monkeypatch):
    _, test_engine = api_client
    with Session(test_engine) as session:
        startup = Startup(
            name="Northstar",
            description="Payments for clinics.",
            industry="Finance",
            subsector="Payments",
            stage="Seed",
            business_model="SaaS",
        )
        session.add(startup)
        session.flush()
        run = ResearchRun(startup_id=startup.id, status="running", current_step="Search 1 of 6")
        session.add(run)
        session.commit()
        run_id = run.id

    monkeypatch.setattr("app.models.database.engine", test_engine)
    create_db_and_tables()

    with Session(test_engine) as session:
        recovered = session.get(ResearchRun, run_id)
        assert recovered.status == "failed"
        assert recovered.current_step == "Interrupted by server restart"
        assert "Start a new run" in recovered.error_message


def test_ollama_timeout_is_recorded_and_research_continues(monkeypatch):
    from app.services import research_pipeline

    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(test_engine)
    source_id = None
    with Session(test_engine) as session:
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
        source = Source(
            research_run_id=run.id,
            investor_id=investor.id,
            url="https://example.com/thesis",
            normalized_url="https://example.com/thesis",
            title="Thesis",
            extracted_text="Investor thesis text",
        )
        session.add(source)
        session.commit()
        run_id = run.id
        source_id = source.id

    monkeypatch.setattr(research_pipeline, "engine", test_engine)
    monkeypatch.setattr(research_pipeline, "generate_queries", lambda _startup: ["test query"] * 6)
    monkeypatch.setattr(
        research_pipeline,
        "search_query",
        lambda session, *_args, **_kwargs: ([session.get(Source, source_id)], []),
    )

    def timeout(*_args, **_kwargs):
        raise TimeoutError("Ollama response timeout; increase OLLAMA_TIMEOUT_SECONDS.")

    monkeypatch.setattr(research_pipeline, "extract_claims", timeout)
    research_pipeline.run_research(run_id)

    with Session(test_engine) as session:
        completed_run = session.get(ResearchRun, run_id)
        events = session.exec(
            select(ResearchEvent).where(ResearchEvent.research_run_id == run_id)
        ).all()
        assert completed_run.status == "completed"
        assert completed_run.progress_step == 6
        assert "Ollama response timeout" in completed_run.error_message
        assert any(event.severity == "error" and "next source" in event.message for event in events)
    test_engine.dispose()
