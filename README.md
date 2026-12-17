# SignalScout

SignalScout is a locally hosted, evidence-backed investor research terminal. It searches public investor sources for a startup thesis, groups pages by investor, verifies extracted claims against verbatim source text, and gives founders the final say on every recommendation and introduction.

The interface is served by FastAPI using Jinja2, responsive CSS, and vanilla JavaScript. No Streamlit runtime or automatic investor outreach is used.

## Requirements

- Python 3.14 or newer
- A [Tavily API key](https://tavily.com/) for live web search
- A local [Ollama](https://ollama.com/) service and a pulled model (default: `llama3.1`)

Install dependencies and configure credentials:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:TAVILY_API_KEY = "your-tavily-api-key"
$env:OLLAMA_MODEL = "llama3.1"
ollama pull llama3.1
uvicorn app.main:app --reload --log-config log_config.json

```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Configuration can also be supplied through environment variables or a local `.env` file. For a non-reloading local launch, `python main.py` starts the same FastAPI application.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./signalscout.db` | SQLModel database URL |
| `TAVILY_API_KEY` | unset | Required for live Tavily searches |
| `OLLAMA_MODEL` | `llama3.1` | Local extraction model |
| `OLLAMA_HOST` | `http://localhost:11434` | Local Ollama endpoint |
| `OLLAMA_TIMEOUT_SECONDS` | `300` | Maximum wait per local extraction request |
| `REQUEST_TIMEOUT_SECONDS` | `10` | Reader request timeout |
| `MAX_SOURCE_CHARS` | `200000` | Maximum retained source text |

SQLite runs in WAL mode with foreign-key enforcement. The application stores profiles, research runs, discovered investors and sources, verified claims, match scores, founder decisions, and editable drafts in the configured database.

## Research workflow

1. Save a startup profile and launch a background research run.
2. SignalScout creates six targeted searches for the selected country and calls Tavily with basic search depth and that country.
3. Source URLs are normalized and deduplicated. Successful source text from the last seven days is reused; short search snippets fall back to Jina Reader.
4. Public investor pages are grouped by their registrable-looking domain. Ollama is prompted to treat page content as untrusted data and return structured claims with verbatim supporting quotes.
5. Claims are accepted only when their source URL matches and the quoted text occurs exactly in the saved source.
6. Investor fit and evidence coverage are computed deterministically from the five weighted criteria: industry/subsector (25), stage (25), geography (20), business model (15), and funding size (15).
7. Founders may approve, reject, or request more research. Draft creation is gated on an explicit approval, and SignalScout never sends email.

Research runs execute as in-process FastAPI background tasks, so keep the server running until the run completes. Runs interrupted by a server restart are marked failed at startup and can be retried from the research console. The live process log records query execution, page retrieval and cache hits, Ollama extraction, quote validation, failures, and deterministic scoring. Local model extraction may take several minutes per source; the default response timeout is 300 seconds and can be changed with `OLLAMA_TIMEOUT_SECONDS`.

The browser refreshes run status every two seconds with `GET /api/research/{run_id}`. An HTTP `200 OK` in the server log means that status request succeeded; the actual background research outcome is the `status` field (`running`, `completed`, or `failed`) and the events shown in the console.

## API

- `POST`, `GET /api/startups` and `GET /api/startups/{startup_id}`
- `GET /api/startups/{startup_id}/research-runs`
- `POST /api/research/{startup_id}`
- `GET /api/research/{run_id}` and `GET /api/research/{run_id}/investors`
- `POST /api/matches/{match_id}/decision`
- `POST /api/decisions/{decision_id}/draft` (omit the body to generate; provide `subject` and `body` to save edits)

The interactive API reference is available at `/docs`.

## Security and research limitations

The reader accepts only HTTP(S), resolves hostnames, and rejects private, loopback, link-local, reserved, unspecified, and multicast IP destinations before any page fetch. Reader calls use a bounded timeout, redirects are disabled for Jina retrieval, and extracted page text is capped. Search and extraction failures are logged and surfaced on their research run; results are public-source signals, not investment advice or predictions.

Search quality depends on Tavily availability and extraction quality depends on the configured local Ollama model. Search failures are isolated per query; failed retrievals and unverified claims are not presented as supported evidence. Founder decisions and outreach remain human-controlled.

## Tests

Run the focused unit tests from the repository root:

```powershell
pytest
```

Tests cover URL normalization and deduplication, SSRF rejection, exact-quote verification, deterministic fit scoring with unknown fields, and approval-gated draft generation.