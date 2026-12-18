# SignalScout

SignalScout is a locally hosted, evidence-backed investor research terminal. It searches public investor sources for a startup thesis, groups pages by investor, verifies extracted claims against verbatim source text, and gives founders the final say on every recommendation and introduction.

The interface is served by FastAPI using Jinja2, responsive CSS, and vanilla JavaScript. No Streamlit runtime or automatic investor outreach is used.

## Requirements

- Python 3.14 or newer
- [Ollama](https://ollama.com/) for open-weight local extraction
- A [Tavily free-tier API key](https://tavily.com/) for live web search
- Optional free-tier extraction keys from [Google AI Studio](https://aistudio.google.com/apikey), [Groq](https://console.groq.com/keys), and [OpenRouter](https://openrouter.ai/keys)

Install dependencies and prepare a private environment file:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
ollama pull qwen2.5:3b
uvicorn app.main:app --reload --log-config log_config.json
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Add a Tavily key from its free plan to `.env`. Extraction works with Ollama alone; cloud providers are optional fallbacks and must use the listed free-access models with free-tier accounts only. Do not enable paid billing, paid credits, or premium subscriptions. If free quotas are exhausted, the providers may return errors and research will continue with the remaining providers or show a failure; the app does not intentionally switch to paid models.

`.env` is ignored by Git; never commit API keys. `.env.example` contains blank credential fields and the free model allowlist. Startup profile and source text are sent to an enabled hosted provider when local extraction fails; use public, non-confidential information only. For a strictly local LLM run, set `EXTRACTION_PROVIDER_ORDER=ollama` and remove hosted provider keys from `.env`. For a non-reloading local launch, `python main.py` starts the same FastAPI application.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./signalscout.db` | SQLModel database URL |
| `TAVILY_API_KEY` | unset | Required for live Tavily searches |
| `OLLAMA_MODEL` | `qwen2.5:3b` | Open-weight local extraction model |
| `OLLAMA_HOST` | `http://localhost:11434` | Local Ollama endpoint |
| `OLLAMA_TIMEOUT_SECONDS` | `120` | Maximum wait for a local Ollama extraction request |
| `EXTRACTION_PROVIDER_TIMEOUT_SECONDS` | `60` | Maximum wait per hosted-provider request before retry or failover |
| `OLLAMA_NUM_PREDICT` | `2048` | Maximum output tokens, reducing truncated JSON responses |
| `EXTRACTION_MAX_INPUT_CHARS` | `30000` | Source text sent to each model; all quotes are verified against the full stored source |
| `EXTRACTION_PROVIDER_ORDER` | `ollama,gemini,groq,openrouter` | Local-first provider failover order |
| `EXTRACTION_PROVIDER_RETRIES` | `2` | Retries for timeouts, 429 rate limits, and transient 5xx errors |
| `EXTRACTION_RETRY_BASE_SECONDS` | `1` | Initial exponential retry delay |
| `EXTRACTION_RETRY_MAX_SECONDS` | `20` | Maximum retry delay; longer provider `Retry-After` values trigger fallback instead of an early retry |
| `EXTRACTION_MIN_INTERVAL_SECONDS` | `1` | Minimum gap between requests to the same hosted provider in this process |
| `EXTRACTION_GEMINI_MIN_INTERVAL_SECONDS` | `12` | Conservative Gemini free-tier request spacing; adjust to your project quota |
| `EXTRACTION_GROQ_MIN_INTERVAL_SECONDS` | `2` | Conservative Groq request spacing; adjust to your organization quota |
| `EXTRACTION_OPENROUTER_MIN_INTERVAL_SECONDS` | `3` | Conservative OpenRouter free-model request spacing; adjust to your key/model quota |
| `GEMINI_API_KEY` / `GEMINI_MODEL` | unset / `gemini-2.5-flash` | Optional free-tier Google Gemini provider |
| `GROQ_API_KEY` / `GROQ_MODEL` | unset / `openai/gpt-oss-20b` | Optional free-tier Groq provider |
| `OPENROUTER_API_KEY` / `OPENROUTER_MODEL` | unset / `liquid/lfm-3-1.7b:free` | Optional zero-price OpenRouter model |
| `REQUEST_TIMEOUT_SECONDS` | `10` | Reader request timeout |
| `MAX_SOURCE_CHARS` | `200000` | Maximum retained source text |

SQLite runs in WAL mode with foreign-key enforcement. The application stores profiles, research runs, discovered investors and sources, verified claims, match scores, founder decisions, and editable drafts in the configured database.

## Research workflow

1. Save a startup profile and launch a background research run.
2. SignalScout creates six targeted searches for the selected country and calls Tavily with basic search depth and that country.
3. Source URLs are normalized and deduplicated. Successful source text from the last seven days is reused; short search snippets fall back to Jina Reader.
4. Public investor pages are grouped by their registrable-looking domain. The configured extraction providers are tried in order. Each receives a bounded source excerpt, prompt-injection fencing, and a strict JSON schema; the extractor limits claims and quote length to avoid output truncation.
5. Claims are accepted only when their source URL matches and the quoted text occurs exactly in the saved source.
6. Investor fit and evidence coverage are computed deterministically from the five weighted criteria: industry/subsector (25), stage (25), geography (20), business model (15), and funding size (15).
7. Founders may approve, reject, or request more research. Draft creation is gated on an explicit approval, and SignalScout never sends email.

Research runs execute as in-process FastAPI background tasks, so keep the server running until the run completes. Runs interrupted by a server restart are marked failed at startup and can be retried from the research console. The live process log records provider selection, each attempt, retry delays, failover, quote validation, failures, and deterministic scoring. Transient hosted-provider errors and rate limits honor provider `Retry-After` headers where possible and use bounded exponential backoff; a timed-out local Ollama request, permanent errors, and invalid JSON move directly to the next provider. A longer provider delay than `EXTRACTION_RETRY_MAX_SECONDS` also triggers failover rather than retrying too early. The minimum request interval is process-local; if deploying multiple worker processes, configure a shared rate limiter externally to coordinate their combined traffic.

Provider documentation: [Groq structured outputs and rate limits](https://console.groq.com/docs/structured-outputs), [Gemini structured output and quotas](https://ai.google.dev/gemini-api/docs/structured-output), and [OpenRouter structured outputs, model support, and limits](https://openrouter.ai/docs/guides/features/structured-outputs).

The browser refreshes run status every two seconds with `GET /api/research/{run_id}`. An HTTP `200 OK` in the server log means that status request succeeded; the actual background research outcome is the `status` field (`running`, `completed`, or `failed`) and the events shown in the console.

## API

- `POST`, `GET /api/startups` and `GET /api/startups/{startup_id}`
- `GET /api/startups/{startup_id}/research-runs`
- `POST /api/research/{startup_id}`
- `GET /api/research/{run_id}` and `GET /api/research/{run_id}/investors`
- `POST /api/matches/{match_id}/decision`
- `POST /api/decisions/{decision_id}/draft` (omit the body to generate; provide `subject` and `body` to save edits)

The interactive API reference is available at `/docs`.

## Competition submission kit

- [Devpost project-page draft](docs/DEVPOST_DRAFT.md)
- [No-cost judge setup](docs/JUDGE_SETUP.md)
- [Hosted deployment guide](docs/DEPLOYMENT.md)
- [Architecture diagram](docs/ARCHITECTURE.md)
- [AI disclosure](docs/AI_DISCLOSURE.md)
- [Time-saved report](docs/TIME_SAVED.md)
- [Human judgment](docs/HUMAN_JUDGMENT.md)
- [Responsible AI](docs/RESPONSIBLE_AI.md)
- [Three-minute demo script](docs/DEMO_SCRIPT.md)

## Security and research limitations

The reader accepts only HTTP(S), resolves hostnames, and rejects private, loopback, link-local, reserved, unspecified, and multicast IP destinations before any page fetch. Reader calls use a bounded timeout, redirects are disabled for Jina retrieval, and extracted page text is capped. Search and extraction failures are logged and surfaced on their research run; results are public-source signals, not investment advice or predictions.

Search quality depends on Tavily availability and extraction quality depends on the configured free-tier models and account-specific quotas. The application allowlists the disclosed hosted model IDs but cannot inspect or enforce whether an account has paid billing enabled; operators must use free-tier accounts and disable paid billing. Search failures are isolated per query; failed retrievals and unverified claims are not presented as supported evidence. Fit scores are deterministic alignment signals, not funding predictions. Founder decisions and outreach remain human-controlled.

## Tests

Run the focused unit tests from the repository root:

```powershell
pytest
```

Tests cover URL normalization and deduplication, SSRF rejection, exact-quote verification, deterministic fit scoring with unknown fields, and approval-gated draft generation.