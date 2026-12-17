import httpx
import pytest
from types import SimpleNamespace

from app.models.schemas import ExtractedClaim, ExtractionResult
from app.models.tables import Source, Startup
from app.services.evidence_extractor import extract_claims


def make_source():
    return Source(
        research_run_id=1,
        investor_id=1,
        url="https://fund.example/thesis",
        normalized_url="https://fund.example/thesis",
        title="Investment thesis",
        extracted_text="We back early-stage fintech teams in India.",
    )


def make_startup():
    return Startup(
        name="Northstar",
        description="A healthcare payments platform.",
        industry="Financial services",
        subsector="Healthcare payments",
        stage="Seed",
        geography="India",
        business_model="SaaS",
    )


def test_extractor_streams_and_validates_structured_output(monkeypatch):
    expected = ExtractionResult(
        claims=[
            ExtractedClaim(
                source_url="https://fund.example/thesis",
                criterion="industry_subsector",
                value="Fintech",
                assessment="match",
                supporting_text="We back early-stage fintech teams in India.",
                confidence=0.9,
            )
        ]
    )

    class FakeClient:
        def __init__(self, *, host, timeout):
            assert host
            assert timeout > 0

        def chat(self, **kwargs):
            assert kwargs["stream"] is True
            assert kwargs["think"] is False
            assert kwargs["options"]["temperature"] == 0
            assert kwargs["keep_alive"] == "10m"
            serialized = expected.model_dump_json()
            return iter(
                SimpleNamespace(message=SimpleNamespace(content=serialized[offset : offset + 17]))
                for offset in range(0, len(serialized), 17)
            )

    monkeypatch.setattr("app.services.evidence_extractor.ollama.Client", FakeClient)

    result = extract_claims(make_source(), make_startup())

    assert result == expected


def test_extractor_turns_model_read_timeout_into_actionable_error(monkeypatch):
    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        def chat(self, **_kwargs):
            def timed_out_stream():
                raise httpx.ReadTimeout("read timed out")
                yield

            return timed_out_stream()

    monkeypatch.setattr("app.services.evidence_extractor.ollama.Client", FakeClient)

    with pytest.raises(TimeoutError, match="OLLAMA_TIMEOUT_SECONDS"):
        extract_claims(make_source(), make_startup())


def test_extractor_disables_thinking_and_reports_empty_final_content(monkeypatch):
    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        def chat(self, **kwargs):
            assert kwargs["think"] is False
            return iter(
                [
                    SimpleNamespace(
                        message=SimpleNamespace(content="", thinking="reasoning only")
                    )
                ]
            )

    monkeypatch.setattr("app.services.evidence_extractor.ollama.Client", FakeClient)

    with pytest.raises(ValueError, match="no final JSON content") as error:
        extract_claims(make_source(), make_startup())

    assert "thinking output ignored: 14 characters" in str(error.value)
