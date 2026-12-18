# Devpost project-page draft

## Project name

SignalScout

## Tagline

Investor research with receipts.

## Short description

SignalScout helps early-stage founders discover potentially relevant investors, inspect the public evidence behind each match, and decide themselves whether to prepare an introduction.

## The problem

Founders often spend hours searching investor websites, portfolio pages, funding announcements, and directories. The information is fragmented and may be stale or about portfolio companies rather than the investor's own thesis. A list of names without sources is hard to trust.

## What SignalScout does

1. The founder enters a startup profile: sector, subsector, stage, geography, business model, target raise, and traction.
2. SignalScout creates six targeted search queries and searches public pages.
3. It normalizes and deduplicates URLs, reuses successful source text cached for up to seven days, and records live versus cached retrieval.
4. A configured free/open-weight model extracts investor claims. The application rejects claims unless the URL matches and the supporting quote appears verbatim in the stored source.
5. A deterministic matcher scores five criteria and separately reports evidence coverage, mismatches, and unknown fields.
6. The founder inspects sources and quotes, then records Approve, Reject, or Needs More Research. Approval is required before an editable introduction draft can be created.

SignalScout never sends email and does not decide whether a founder should raise money or invest.

## Why it is different

Every displayed claim links to a public source, exact quote, and retrieval time. Fit is an alignment signal, not a prediction of funding likelihood. Unknown information stays unknown rather than being silently treated as a match.

## Built with

FastAPI, SQLModel, SQLite WAL, vanilla JavaScript/CSS, Tavily Search, Jina Reader for short-page fallback, Ollama, and optional free-tier Gemini, Groq, and OpenRouter endpoints. Query generation, scoring, and draft composition are deterministic application code; models are used only for claim extraction.

## Human checkpoint

The founder reviews the evidence and records a decision. Only an explicit approval unlocks an editable draft. The founder must still review, edit, and copy it; no message is sent automatically. See [Human Judgment](HUMAN_JUDGMENT.md).

## Responsible AI and access

The runtime is restricted to the declared open-weight model and free-access hosted model IDs. Hosted keys must belong to free tiers with paid billing disabled. The repository does not include credentials. Public-source research can be incomplete or misleading; exact quote matching does not prove that the interpretation is correct. See [AI Disclosure](AI_DISCLOSURE.md) and [Responsible AI](RESPONSIBLE_AI.md).

## Demo and testing

- Public source repository: https://github.com/NexVixTh/Signal-Scout
- No hosted demo is currently published. Judges can run the app locally at no cost using the [Judge Setup Guide](JUDGE_SETUP.md), an Ollama open-weight model, and a Tavily free-tier key.
- Demo video: add the YouTube or Vimeo URL after recording the [2:50 demo script](DEMO_SCRIPT.md).

## Project impact

The [Time-Saved Report](TIME_SAVED.md) gives a transparent preliminary estimate and its assumptions. It is an estimate, not a controlled benchmark.
