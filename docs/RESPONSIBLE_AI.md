# Responsible AI

## Data used

The system processes founder-entered company details and public investor web pages. It stores profiles, search results, retrieved source text, verified claims, scores, decisions, and drafts in a local SQLite database. Successful source text may be reused from the local cache for up to seven days.

If a hosted fallback is enabled and called, the startup profile and bounded source excerpt are sent to that provider. Google AI Studio's free-tier terms state that submitted content may be used to improve Google's products; the OpenRouter endpoint's model/provider retention terms also apply. Do not enter confidential, personal, or unreleased business information. `.env` keys are ignored by Git and must never be published.

## Human oversight

The product presents source links, exact quotes, retrieval times, mismatches, and unknowns. A quote must occur exactly in the source before it is saved, but literal matching cannot prove that the quote is interpreted correctly or that the publisher is accurate. The founder reviews evidence and makes the decision. Drafts remain locked until approval and are never sent automatically.

## Fairness and limitations

- The matcher uses five business-fit criteria: industry/subsector (25%), stage (25%), geography (20%), business model (15%), and funding size (15%). It does not use founder demographics or protected traits.
- Public web coverage is uneven. Search ranking and source availability can favor visible, English-language, larger, or better-indexed funds.
- Investor grouping uses a domain heuristic and can merge or split organizations incorrectly.
- Pages can be stale, promotional, incomplete, or about a portfolio company rather than the investor.
- A model can return plausible but unsupported or misinterpreted statements. Invalid URLs and non-verbatim quotes are rejected; valid quotes can still be irrelevant or misleading.
- Free hosted endpoints can be rate-limited, unavailable, or change their free quota. Small local models can be slow and produce poor evidence.
- Scores measure alignment of known criteria, not funding likelihood, investment quality, or suitability for a particular founder.

## Mitigations and failure behavior

Prompt-injection text is fenced as untrusted source data. The page reader permits HTTP(S) and rejects private, loopback, and reserved IP destinations. Claims are checked against the exact source URL and text; unknown fields remain unknown. Provider failures are surfaced in the live console and trigger configured free-provider fallback. If no claim verifies, the matrix reports that instead of inventing evidence.

SignalScout is a research aid, not financial, legal, or investment advice.
