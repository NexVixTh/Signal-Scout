# Time-saved report

## Scope

This estimate concerns investor discovery and evidence triage for one startup profile. It does not claim that SignalScout replaces diligence, legal review, founder judgment, or outreach.

## Transparent estimate

| Work | Manual baseline assumption | SignalScout estimate |
| --- | --- | --- |
| Screen up to 30 search-result pages | 30 pages x 2 minutes each = 60 minutes | Search, cache reuse, reading, extraction, and scoring: approximately 16-24 minutes |
| Compare and organize evidence | Approximately 20 minutes | Included in ranked matrix and source drawer |
| Founder review and decision | Approximately 0-? minutes | Approximately 10-15 minutes to inspect evidence and record decisions |
| Total | Approximately 80 minutes | Approximately 26-39 minutes |

Under these assumptions, estimated time saved is approximately 41-54 minutes (about 51-68%). The manual per-page and synthesis times are assumptions, not a controlled user study.

## Runtime evidence and caveats

A research-console excerpt supplied during development showed about eight minutes elapsed by the start of search 3/6. That was a partial run, not a measured completion time; a linear projection suggests roughly 16-24 minutes for a complete run, but provider throttling, cache hits, network latency, and model choice can change it substantially.

A local-only Qwen2.5 3B smoke test on the RTX 2050 took 56.8 seconds on its first request and returned claims with quotes that did not match the source. Those claims should be rejected. This is a concrete example that local inference can reduce API dependence while worsening speed and usable evidence yield.

The report should be updated with a timed, completed demo run and a timed manual comparison before presenting the estimate as a measured result. If the run produces few verified claims, the time saved may be lower or negative.
