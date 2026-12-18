# AI disclosure

## Runtime models and providers

Only the following hosted model IDs are permitted by the application. Cloud API keys must be associated with free-tier access and paid billing must be disabled. The application cannot inspect the billing plan associated with a key.

| Model | Provider and role | Access plan for this submission | Data/call behavior |
| --- | --- | --- | --- |
| `qwen2.5:3b` | Ollama local runtime; extracts investor claims into the structured schema | Open-weight model downloaded and run locally; no hosted inference call | Receives one bounded source excerpt and the startup profile per attempted source |
| `gemini-2.5-flash` | Google Gemini API; structured claim extraction fallback | Google AI Studio Free tier only; no paid billing | Free-tier terms state submitted content may be used to improve Google products; do not send confidential data |
| `openai/gpt-oss-20b` | Groq API; structured claim extraction fallback | Free access/quota only; no Developer upgrade or paid usage | Organization/model limits are account-specific; 429s trigger bounded retry/fallback |
| `liquid/lfm-3-1.7b:free` | OpenRouter; structured claim extraction fallback | The `:free` model endpoint lists zero prompt/completion pricing | Shared upstream capacity may be throttled; provider retention policies apply |

Model IDs are allowlisted in code to prevent accidental configuration of a different hosted model. A model allowlist cannot detect whether a participant enabled paid billing on their provider account; each operator must verify free-tier access and keep paid billing disabled.

## Other AI and data tools

| Tool | Role | Access plan |
| --- | --- | --- |
| Tavily Search | Executes six basic web searches per run, up to five results per query | Tavily's published free Researcher plan currently lists 1,000 credits/month and no credit card |
| Jina Reader | Retrieves readable text only when a search result has fewer than 300 characters | Public no-key reader endpoint; subject to its service terms and limits |
| Query generation, scoring, and drafts | Deterministic Python rules/templates; no model is called | Local application code |

## Calls and token estimates

- Six Tavily basic-search requests per run; each returns at most five results, so there are at most 30 result pages before URL deduplication and cache reuse.
- Up to 30 unique sources may be prepared for extraction. Jina is called only for short search content.
- Each source uses the configured provider order. With four providers and two retries per provider, the theoretical ceiling is 12 model requests per source, or 360 per 30-source run. This is a failure-path upper bound, not typical usage; successful extraction usually stops at the first valid provider.
- Each model receives at most 30,000 source characters plus the prompt. A rough conversion is up to 7,500 source input tokens (30,000 characters / 4) plus prompt tokens; output is capped at 2,048 tokens. Tokenizers differ, and exact usage is not reported uniformly, so these are configuration-based estimates, not measured billing data.
- The application has no autonomous multi-turn agent loop. It extracts at most five claims per source and verifies each before storage.

## AI-assisted development disclosure

AI-assisted coding and workflow design used Copilot SDK in VS Code. The coding assistant is not called by the SignalScout runtime. The exact underlying coding-assistant model/version was not recorded in this repository and should be added by the project owner if the submission form requires that detail.

## Official access and policy references

- [Tavily pricing](https://www.tavily.com/pricing)
- [Groq rate limits](https://console.groq.com/docs/rate-limits)
- [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing)
- [OpenRouter free model endpoint details](https://openrouter.ai/api/v1/models/liquid/lfm-3-1.7b:free/endpoints)
- [Ollama Qwen2.5 3B model details](https://ollama.com/library/qwen2.5:3b)

Access plans and free quotas can change. Recheck these pages before recording the demo. Do not submit a run that used paid credits, a paid API tier, or a premium subscription.
