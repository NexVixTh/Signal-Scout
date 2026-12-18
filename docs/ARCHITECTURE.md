# SignalScout architecture

```mermaid
flowchart LR
    Founder[Founder] -->|Startup profile| UI[Vanilla HTML/CSS/JS]
    UI -->|Shared password session| Gate[Password gate]
    Gate -->|FastAPI REST| API[FastAPI]
    API --> Run[Background research run]
    Run --> Query[Six deterministic search queries]
    Query -->|Basic search; country| Tavily[Tavily free tier]
    Tavily --> Normalize[Normalize URLs and deduplicate]
    Normalize --> SSRF[Resolve and reject private/loopback destinations]
    SSRF --> Cache{SQLite source cache\nunder 7 days?}
    Cache -->|Hit| Source[Stored source text]
    Cache -->|Miss| Fetch[Page reader]
    Fetch -->|Snippet under 300 chars| Jina[Jina Reader]
    Fetch --> Source
    Jina --> Source
    Source --> Model{Free/open-weight\nprovider chain}
    Model --> Ollama[Ollama + Qwen2.5 3B]
    Model --> Gemini[Gemini 2.5 Flash free tier]
    Model --> Groq[GPT-OSS 20B on Groq free tier]
    Model --> OpenRouter[LFM 3 1.7B :free]
    Ollama --> Extract[Structured claim extraction]
    Gemini --> Extract
    Groq --> Extract
    OpenRouter --> Extract
    Extract --> Verify[Exact source URL and quote verification]
    Verify -->|Verified claims only| Score[Deterministic weighted fit and coverage]
    Verify -->|Invalid output| Fallback[Next configured free provider]
    Fallback --> Model
    Score --> Matrix[Investor intelligence matrix]
    Matrix -->|Sources, quotes, unknowns| Review[Founder review and decision]
    Review -->|Approve only| Draft[Editable, deterministic draft]
    Draft -->|Founder copies manually| Founder
```

## Data boundaries

- The hosted judge demo places one shared password gate before the UI and API. All authenticated users share one SQLite workspace; it is not a multi-user account system.
- Startup profile, search queries, run events, source cache, claims, matches, decisions, and drafts are stored in local SQLite.
- Tavily receives six queries per run. Jina Reader receives a page URL only when Tavily content is too short.
- The selected model provider receives the startup profile and bounded source excerpt. Ollama runs locally; hosted fallback providers receive that data only when called.
- Exact quote and URL checks run before a claim can be saved. Matching and draft composition use application code, not an LLM.
- No email provider or send-email route is present.

## Trust boundaries

Search results and page text are untrusted. The reader validates public destinations, and extraction prompts fence source text as untrusted. A valid JSON response is not by itself evidence: URL and verbatim quote checks are required. The founder remains responsible for interpreting sources and making decisions.
