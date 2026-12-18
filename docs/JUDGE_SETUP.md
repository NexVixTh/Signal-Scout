# No-cost judge setup

Use the [hosted deployment guide](DEPLOYMENT.md) for the password-protected Railway demo. This remains a local test environment if no hosted instance is published. All local API credentials remain on the judge's machine in `.env`.

## Requirements

- Python 3.14+
- Ollama
- A Tavily free account/API key for live search
- Optional free-tier Gemini, Groq, or OpenRouter credentials for hosted extraction fallbacks

The provider plans and quotas can change. Do not enable paid billing, paid credits, or premium subscriptions. If a free quota is exhausted, wait for reset or continue with another permitted free provider; do not upgrade for the demo.

## Install and start

From PowerShell:

```powershell
git clone https://github.com/NexVixTh/Signal-Scout.git
Set-Location Signal-Scout
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ollama pull qwen2.5:3b
Copy-Item .env.example .env
```

Open `.env` and add a Tavily key created on its free plan. The currently published Tavily pricing page lists 1,000 free API credits per month and says no credit card is required. Leave hosted model keys blank for local-only extraction, or add keys created on free tiers only. Do not paste credentials into source files, screenshots, Devpost, or video.

PowerShell environment variables override `.env`. If an older model is selected unexpectedly, check `Get-ChildItem Env:OLLAMA_MODEL`; for this terminal, explicitly set `$env:OLLAMA_MODEL = "qwen2.5:3b"` and restart the app.

Start the app:

```powershell
uvicorn app.main:app --reload --log-config log_config.json
```

Open `http://127.0.0.1:8000`.

## Run the workflow

1. Create a profile using public, non-confidential startup information.
2. Start research and watch all six queries, fetched/cached sources, extraction attempts, and verification events.
3. Open Investors. Inspect the fit score, evidence coverage, mismatches, unknown fields, and source drawer.
4. In Review & Draft, record a decision and founder note.
5. Confirm that Reject and Needs More Research do not unlock a draft. Approve an investor to unlock the editable draft. SignalScout never sends email.

The local 3B model is a no-cost option, not a quality guarantee. Its output is checked against source URLs and verbatim text; invalid claims are rejected and trigger fallback when another provider is configured. With only local extraction configured, a run may contain no verified claims.

## Optional free-tier extraction

`.env.example` uses the allowlisted free-access model IDs. To prioritize hosted responses during a demo, set:

```env
EXTRACTION_PROVIDER_ORDER=gemini,groq,openrouter,ollama
```

Use only a free-tier account for each key, with paid billing disabled. Gemini free-tier inputs may be used to improve Google's products; OpenRouter model/provider retention policies also apply. Use public startup data only. Free endpoints may throttle or return errors; a no-cost test is not a service-level guarantee.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The app's default SQLite database is local. Research runs are in-process and stop if the server exits.
