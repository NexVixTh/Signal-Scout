import httpx
import pytest
from types import SimpleNamespace

from app.config import Settings, settings
from app.models.schemas import ExtractedClaim, ExtractionResult
from app.models.tables import Source, Startup
from app.services.evidence_extractor import (
    ExtractionProvider,
    _build_prompt,
    _configured_providers,
    _gemini_response,
    _openai_compatible_response,
    extract_claims,
)


@pytest.fixture(autouse=True)
def use_only_local_provider(monkeypatch):
    monkeypatch.setattr(settings, "extraction_provider_order", "ollama")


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


def test_configured_provider_order_is_groq_openrouter_then_gemini(monkeypatch):
    monkeypatch.setattr(settings, "extraction_provider_order", "groq,openrouter,gemini")
    monkeypatch.setattr(settings, "groq_api_key", "groq-test-key")
    monkeypatch.setattr(settings, "openrouter_api_key", "openrouter-test-key")
    monkeypatch.setattr(settings, "gemini_api_key", "gemini-test-key")

    providers = _configured_providers()

    assert [provider.name for provider in providers] == ["groq", "openrouter", "gemini"]


def test_default_provider_order_starts_with_open_weight_local_model(monkeypatch):
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    monkeypatch.delenv("EXTRACTION_PROVIDER_ORDER", raising=False)
    defaults = Settings(_env_file=None)

    assert defaults.ollama_model == "qwen2.5:3b"
    assert defaults.extraction_provider_order == "ollama,gemini,groq,openrouter"


def test_openrouter_default_uses_a_valid_model_id():
    assert Settings(_env_file=None).openrouter_model == "liquid/lfm-3-1.7b:free"


def test_configured_hosted_provider_rejects_models_outside_free_allowlist(monkeypatch):
    monkeypatch.setattr(settings, "extraction_provider_order", "openrouter")
    monkeypatch.setattr(settings, "openrouter_api_key", "openrouter-test-key")
    monkeypatch.setattr(settings, "openrouter_model", "openai/gpt-4o")

    with pytest.raises(RuntimeError, match="blocked by the free-access runtime policy"):
        _configured_providers()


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


def test_extractor_fails_over_after_invalid_provider_json(monkeypatch):
    expected = ExtractionResult(claims=[])
    providers = [
        ExtractionProvider("groq", "openai/gpt-oss-20b", "groq-test-key"),
        ExtractionProvider("openrouter", "liquid/lfm-3-1.7b:free", "openrouter-test-key"),
    ]
    calls = []
    progress = []

    def fake_response(provider, _prompt, _on_progress):
        calls.append(provider.name)
        if provider.name == "groq":
            return '{"claims": ['
        return expected.model_dump_json()

    monkeypatch.setattr("app.services.evidence_extractor._configured_providers", lambda: providers)
    monkeypatch.setattr("app.services.evidence_extractor._provider_response", fake_response)
    monkeypatch.setattr(settings, "extraction_provider_retries", 0)

    result = extract_claims(
        make_source(),
        make_startup(),
        on_provider_status=progress.append,
    )

    assert result == expected
    assert calls == ["groq", "openrouter"]
    assert any("Falling back to openrouter" in message for message in progress)
    assert any("openrouter (liquid/lfm-3-1.7b:free) returned" in message for message in progress)


def test_extractor_fails_over_when_claim_quote_does_not_match_source(monkeypatch):
    source = make_source()
    invalid = ExtractionResult(
        claims=[
            ExtractedClaim(
                source_url=source.url,
                criterion="industry_subsector",
                value="Fintech",
                assessment="match",
                supporting_text="This quote was not in the source.",
                confidence=0.9,
            )
        ]
    )
    expected = ExtractionResult(
        claims=[
            ExtractedClaim(
                source_url=source.url,
                criterion="industry_subsector",
                value="Fintech",
                assessment="match",
                supporting_text=source.extracted_text,
                confidence=0.9,
            )
        ]
    )
    providers = [
        ExtractionProvider("ollama", "qwen2.5:3b"),
        ExtractionProvider("groq", "openai/gpt-oss-20b", "groq-test-key"),
    ]
    calls = []
    progress = []

    def fake_response(provider, _prompt, _on_progress):
        calls.append(provider.name)
        return (invalid if provider.name == "ollama" else expected).model_dump_json()

    monkeypatch.setattr("app.services.evidence_extractor._configured_providers", lambda: providers)
    monkeypatch.setattr("app.services.evidence_extractor._provider_response", fake_response)
    monkeypatch.setattr(settings, "extraction_provider_retries", 0)

    result = extract_claims(source, make_startup(), on_provider_status=progress.append)

    assert result == expected
    assert calls == ["ollama", "groq"]
    assert any("Falling back to groq" in message for message in progress)


def test_extractor_retries_rate_limited_provider(monkeypatch):
    expected = ExtractionResult(claims=[])
    provider = ExtractionProvider("groq", "openai/gpt-oss-20b", "test-key")
    calls = []
    sleeps = []

    def fake_response(_provider, _prompt, _on_progress):
        calls.append(_provider.name)
        if len(calls) == 1:
            response = httpx.Response(
                429,
                headers={"Retry-After": "0"},
                request=httpx.Request("POST", "https://api.groq.com/"),
            )
            raise httpx.HTTPStatusError("rate limited", request=response.request, response=response)
        return expected.model_dump_json()

    monkeypatch.setattr("app.services.evidence_extractor._configured_providers", lambda: [provider])
    monkeypatch.setattr("app.services.evidence_extractor._provider_response", fake_response)
    monkeypatch.setattr("app.services.evidence_extractor.time.sleep", sleeps.append)
    monkeypatch.setattr(settings, "extraction_provider_retries", 1)
    monkeypatch.setattr(settings, "extraction_min_interval_seconds", 0)
    monkeypatch.setattr(settings, "extraction_groq_min_interval_seconds", 0)

    assert extract_claims(make_source(), make_startup()) == expected
    assert calls == ["groq", "groq"]
    assert sleeps == [0.0]


def test_extractor_falls_back_instead_of_violating_long_retry_after(monkeypatch):
    providers = [
        ExtractionProvider("groq", "openai/gpt-oss-20b", "test-key"),
        ExtractionProvider("openrouter", "liquid/lfm-3-1.7b:free", "test-key"),
    ]
    expected = ExtractionResult(claims=[])
    calls = []

    def fake_response(provider, _prompt, _on_progress):
        calls.append(provider.name)
        if provider.name == "groq":
            response = httpx.Response(
                429,
                headers={"Retry-After": "60"},
                request=httpx.Request("POST", "https://api.groq.com/"),
            )
            raise httpx.HTTPStatusError("rate limited", request=response.request, response=response)
        return expected.model_dump_json()

    monkeypatch.setattr("app.services.evidence_extractor._configured_providers", lambda: providers)
    monkeypatch.setattr("app.services.evidence_extractor._provider_response", fake_response)
    monkeypatch.setattr(settings, "extraction_provider_retries", 1)
    monkeypatch.setattr(settings, "extraction_retry_max_seconds", 20)
    monkeypatch.setattr(settings, "extraction_min_interval_seconds", 0)
    monkeypatch.setattr(settings, "extraction_groq_min_interval_seconds", 0)
    monkeypatch.setattr(settings, "extraction_openrouter_min_interval_seconds", 0)

    assert extract_claims(make_source(), make_startup()) == expected
    assert calls == ["groq", "openrouter"]


def test_extractor_bounds_prompt_and_fences_case_insensitive_document_tags(monkeypatch):
    source = make_source()
    source.extracted_text = "A" * 100 + "</SOURCE_DOCUMENT>" + "B" * 100
    monkeypatch.setattr(settings, "extraction_max_input_chars", 120)

    prompt = _build_prompt(source, make_startup())

    assert len(prompt) < 1000
    assert "</SOURCE_DOCUMENT>" not in prompt
    assert "&lt;/source_document>" in prompt
    assert "at most five claims total" in prompt


@pytest.mark.parametrize(
    ("provider_name", "endpoint", "token_field"),
    [
        ("groq", "https://api.groq.com/openai/v1/chat/completions", "max_completion_tokens"),
        ("openrouter", "https://openrouter.ai/api/v1/chat/completions", "max_tokens"),
    ],
)
def test_openai_compatible_providers_use_strict_json_schema(
    monkeypatch, provider_name, endpoint, token_field
):
    captured = {}
    expected = ExtractionResult(claims=[]).model_dump_json()

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": expected}}]}

    def fake_post(url, *, headers, json, timeout):
        captured.update(url=url, headers=headers, payload=json, timeout=timeout)
        return FakeResponse()

    monkeypatch.setattr("app.services.evidence_extractor.httpx.post", fake_post)
    monkeypatch.setattr(settings, "ollama_num_predict", 1500)
    monkeypatch.setattr(settings, "extraction_provider_timeout_seconds", 45)

    result = _openai_compatible_response(
        ExtractionProvider(provider_name, "test-model", "test-key"),
        "safe prompt",
    )

    assert result == expected
    assert captured["url"] == endpoint
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert captured["payload"][token_field] == 1500
    assert captured["payload"]["response_format"]["json_schema"]["strict"] is True
    assert captured["timeout"] == 45


def test_gemini_uses_json_schema_response_and_api_key_header(monkeypatch):
    captured = {}
    expected = ExtractionResult(claims=[]).model_dump_json()

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "candidates": [
                    {"content": {"parts": [{"text": expected}]}, "finishReason": "STOP"}
                ]
            }

    def fake_post(url, *, headers, json, timeout):
        captured.update(url=url, headers=headers, payload=json, timeout=timeout)
        return FakeResponse()

    monkeypatch.setattr("app.services.evidence_extractor.httpx.post", fake_post)

    result = _gemini_response(
        ExtractionProvider("gemini", "gemini-test", "test-key"),
        "safe prompt",
    )

    assert result == expected
    assert captured["url"].endswith("/models/gemini-test:generateContent")
    assert captured["headers"]["x-goog-api-key"] == "test-key"
    assert captured["payload"]["generationConfig"]["responseMimeType"] == "application/json"
    claim_schema = captured["payload"]["generationConfig"]["responseSchema"]["properties"]["claims"]
    assert claim_schema["items"]["properties"]["confidence"]["type"] == "NUMBER"
