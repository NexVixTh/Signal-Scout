# SignalScout — Product & Engineering Blueprint

## Frontend Architecture (FastAPI + HTML/CSS/JS — No Streamlit)
- Serve UI directly from FastAPI using `Jinja2Templates(directory="app/templates")` and `StaticFiles(directory="app/static", name="static")`.
- Build a clean, modern, high-contrast SaaS interface (inspired by LetsVenture, Gemini Deep Research, Hebbia, and Stensul) with clean typography (`Plus Jakarta Sans` + `Inter` + `JetBrains Mono`), subtle borders, generous whitespace, and clear visual hierarchy.
- Implement the 4 core views seamlessly:
  1. **Startup Profile Intake**: Top profile completion progress bar (`0%–100%`), left vertical section tabs (`Basic Info`, `Sector & Model`, `Traction`, `Round Details`), character counters, multi-select sector chips, and beginner-friendly helper hints under each field.
  2. **Live Research Console**: 2-column live view—left column shows the 6 generated queries and agent step progress; right column streams discovered websites in real time with favicon badges, page titles, source URLs, and `Cached` vs `Live` tags.
  3. **Investor Intelligence Matrix**: Clean multi-column table/grid displaying Rank & Investor Name, Fit Status Badge (`Strong` / `Situational` / `Low`) + `Fit Score` & `Evidence Coverage`, Verified Match bullets, Mismatches, Unknown Fields list, clickable Source Citation drawer (showing verbatim quotes + URLs + timestamps), and Outreach Draft trigger.
  4. **Human Review & Draft Studio**: Top header with `Needs More Research`, `Reject`, and `Approve` buttons; center editable email draft canvas with an inline founder comment popover; right-hand vertical workflow timeline (`Evidence Verified` -> `Fit Scored` -> `Founder Decision` -> `Outreach Ready`).

## Backend & Database Pipeline (SQLite WAL + Tavily + Jina + Ollama)
1. Save startup profiles in SQLite `startups`.
2. `POST /api/research/{startup_id}` creates a `research_runs` row (`status="running"`) and executes asynchronously via FastAPI `BackgroundTasks` using its own `Session(engine)`.
3. `query_generator.py` creates 6 distinct targeted queries per startup and saves them to `research_runs.queries_json`.
4. `web_search.py` runs `TavilyClient.search(..., search_depth="basic", max_results=5, include_raw_content="markdown", country="india")` with per-query `try/except` isolation.
5. **Database-First Deduplication & Caching**: Normalize URLs; reuse SQLite `sources` if < 7 days old and `retrieval_status="success"`. Otherwise use Tavily `raw_content`/`content`, calling Jina Reader (`https://r.jina.ai/<url>`) only if text < 300 chars. Enforce SSRF IP blocking (no private/loopback IPs) and 10s timeout.
6. **Investor Entity Grouping**: Merge multiple pages (thesis, portfolio, news) into a single `investors` record by normalized name/domain.
7. **Grounded Ollama Extraction (`temperature=0`)**: Use `ollama.chat(..., format=ExtractionResult.model_json_schema())` with `<source_document>` prompt-injection fencing. Drop any claim whose `source_url` or `supporting_text` fails verification against `Source.extracted_text`.
8. **Deterministic Scoring**:
   - Weights: `industry_subsector=25`, `funding_stage=25`, `geography=20`, `business_model=15`, `funding_size=15`.
   - `fit_score = round((confirmed_match_weight / known_criteria_weight) * 100, 1)` (0.0 if `known_criteria_weight == 0`).
   - `evidence_coverage = round((known_criteria_weight / 100) * 100, 1)`.
9. **Human Gate**: `POST /api/decisions/{decision_id}/draft` returns HTTP 400 unless `decision.decision == "approve"`.