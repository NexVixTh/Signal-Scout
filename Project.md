# SignalScout: Evidence-Backed Investor Research Agent

* **Challenge:** AI Agents for Founders Challenge
* **Project Category:** AI agent / multi-step entrepreneurial workflow
* **Primary Users:** Early-stage startup founders
* **Initial Market:** Indian pre-seed and seed-stage fintech startups
* **Technology:** Python, FastAPI, Streamlit, SQLite, Tavily Search, Jina Reader, Ollama
* **Runtime Principle:** Free-tier web search and locally executed open-weight AI models

---

## 1. Executive Summary

Raising funds is one of the most important and time-consuming activities for an early-stage startup founder. Finding investors is not particularly difficult; finding investors who are genuinely relevant to a particular startup is much harder.

Founders must investigate venture capital firms, examine their investment thesis, identify their preferred sectors and stages, review their portfolio companies, check their geographical focus, investigate their recent investments, and determine whether approaching them makes sense. This research is frequently spread across investor websites, portfolio pages, news articles, interviews, databases, and spreadsheets.

**SignalScout** is an AI-powered investor research agent that automates this research workflow using live web search. A founder provides a structured startup profile, and the system searches the live internet for potentially relevant investors, reads public investor information, extracts evidence-backed claims, evaluates compatibility, identifies missing information, and prepares personalised introduction drafts.

Unlike a conventional AI chatbot, SignalScout maintains a connection between every important recommendation and its underlying source. The system does not autonomously contact investors or decide which investor should receive a pitch. The founder reviews the evidence and approves, rejects, or requests further research.

> **Core Objective:** Reduce the time founders spend researching potential investors while making investor-selection decisions more transparent and evidence-based.

---

## 2. Problem Statement

Early-stage founders frequently struggle to identify suitable investors:
* An investor may be interested in fintech but only invest in Series A companies.
* Another may invest in seed-stage startups but only operate in the United States.
* Another may have previously invested in payments but no longer be actively investing in that sector.

A simple keyword search cannot reliably distinguish these cases.

### Existing Research Process
1. Founder searches for investors online.
2. Founder opens multiple search results.
3. Founder visits individual VC websites.
4. Founder examines investment theses.
5. Founder checks portfolio companies.
6. Founder searches for previous investments.
7. Founder compares the findings against their startup.
8. Founder records the information in a spreadsheet.
9. Founder writes personalised introductions.

This process requires substantial manual effort and can produce inaccurate or outdated conclusions.

### Specific Problem
Founders lack an efficient research workflow that connects their startup requirements with current, publicly available investor evidence and explains why each potential investor is or is not a good fit.

### Proposed Solution
Build an AI research agent that discovers investors through live web search, gathers evidence from public sources, evaluates fit using transparent criteria, and leaves the final decision to the founder.

---

## 3. Target Users and Initial Scope

The initial version focuses on:
* Indian pre-seed and seed-stage founders
* Fintech startups
* Payments and payment infrastructure companies
* Financial infrastructure and B2B fintech SaaS
* Founders seeking early-stage funding

This narrower scope makes it easier to design meaningful search queries, evaluate investor relevance, and test the quality of recommendations. The underlying architecture can later support other industries and countries.

---

## 4. Product Features

### 4.1 Startup Profile Input
The founder provides information about their startup. The system validates and stores this profile.

| Field | Description |
| :--- | :--- |
| **Startup name** | Name of the company |
| **Description** | What the startup builds |
| **Industry** | Fintech, SaaS, healthtech, etc. |
| **Subsector** | Payments, lending, infrastructure, etc. |
| **Geography** | Country or target market |
| **Funding stage** | Pre-seed, seed, Series A |
| **Funding target** | Desired amount |
| **Business model** | B2B, B2C, SaaS, marketplace |
| **Traction** | Customers, revenue, pilots, usage |
| **Unique value proposition** | What differentiates the company |

### 4.2 Live Investor Discovery
The agent generates targeted search queries based on the startup profile.

**Example Startup:**
* **Industry:** Fintech
* **Subsector:** Payment infrastructure
* **Geography:** India
* **Stage:** Pre-seed
* **Business model:** B2B SaaS

**Possible Queries:**
* `Indian fintech pre-seed venture capital investors`
* `India payment infrastructure startup investors`
* `Indian B2B fintech SaaS seed investors`
* `Indian venture capital funds investing in financial infrastructure`
* `Recent investments in Indian payments startups`

The system sends these queries to a web search API and collects search results containing:
* Page title
* URL
* Search result content
* Domain
* Publication date (if available)
* Search relevance score (if provided)

It then identifies potential investor organisations from those results. The investor list is discovered dynamically and is not restricted to a preloaded list of investors.

### 4.3 Public Website Research
For every discovered investor, the system attempts to locate relevant public information:
1. Official website
2. Investment thesis
3. Portfolio page
4. Individual portfolio company pages
5. Investment announcements
6. Public interviews or statements
7. Public information about investment stage and cheque size

The system reads accessible pages and stores the extracted text with the original URL. If a page is inaccessible, the system records that limitation instead of fabricating its contents.

### 4.4 Evidence Extraction
The AI extracts structured information from retrieved pages.

**Example:**
An investor website states: *"We partner with ambitious founders building financial technology companies across India."*

The system extracts:
* **Claim:** The investor has a fintech investment focus.
* **Geography:** India
* **Source type:** Official investment thesis
* **Supporting text:** The original statement
* **Source URL:** The original page
* **Retrieval timestamp:** When the page was accessed

Every claim must retain its source. If the source does not establish a fact, the value is marked `unknown`.

### 4.5 Investor Fit Evaluation
The matching engine compares the startup profile against extracted investor information using ordinary Python logic rather than asking an LLM to invent a score.

| Criterion | Weight |
| :--- | :--- |
| **Industry and subsector** | 25 |
| **Funding stage** | 25 |
| **Geography** | 20 |
| **Business model** | 15 |
| **Funding size compatibility** | 15 |
| **Total** | **100** |

The interface displays:
* Confirmed matches
* Confirmed mismatches
* Unknown information
* Evidence supporting each conclusion

Unknown information must not be silently treated as a match or a mismatch. Two separate metrics are displayed:
* **Fit score:** Compatibility across criteria for which information is available (e.g., `80/100`).
* **Evidence coverage:** The proportion of weighted criteria supported by usable evidence (e.g., `60/100`).

This is more honest than presenting an apparently precise score based on incomplete research. The score is a research prioritisation aid, not a probability of receiving funding.

### 4.6 Missing Information Detection
The agent explicitly identifies information it could not establish. This prevents the AI from filling gaps with assumptions.

**Examples:**
* Current cheque size not publicly confirmed.
* Current investment activity unknown.
* Pre-seed investment preference not established.
* No clear information about geographical restrictions.
* Portfolio page does not provide investment dates.

### 4.7 Human Review
Before an investor is approved for outreach, the founder must review the recommendation.
* **Available decisions:** `Approve`, `Reject`, `Needs more research`
* Founders can add comments explaining their decision.
* Every decision is saved in the database.
* The system must not automatically send emails or contact investors.

### 4.8 Personalised Introduction Drafts
For approved investors, the AI prepares a draft introduction using:
* Startup description
* Founder-provided traction
* Verified investor thesis
* Relevant portfolio companies
* Evidence-backed reason for approaching the investor

The AI must not invent mutual connections, investor interest, revenue, previous relationships, or funding history. The founder reviews and edits the final message.

---

## 5. Complete System Workflow

1. Founder submits startup profile.
2. Backend validates the profile.
3. Query generator creates targeted search queries.
4. Live search API discovers potential investors and relevant pages.
5. Candidate deduplication removes duplicate URLs and organisations.
6. Page extraction retrieves accessible public content.
7. AI extraction converts relevant content into structured claims.
8. Evidence validation checks that claims have supporting source text.
9. Matching engine evaluates compatibility.
10. Research results are stored in SQLite.
11. Frontend displays investor recommendations and evidence.
12. Founder approves, rejects, or requests additional research.
13. Approved investors become eligible for personalised introduction drafts.
14. Founder reviews and edits the drafts.

---

## 6. System Architecture

The application contains six principal layers:

### Layer 1: Presentation (Streamlit)
* Startup profile form
* Search progress
* Investor results
* Evidence inspection
* Founder review
* Introduction drafts

### Layer 2: Backend API (FastAPI)
* Profile management
* Search initiation
* Research orchestration
* Result retrieval
* Human decisions
* Draft generation

### Layer 3: Live Search and Extraction (Tavily & Jina Reader)
* Discover investor pages
* Retrieve source content
* Capture page metadata
* Handle inaccessible pages
* Deduplicate sources

### Layer 4: AI Processing (Ollama)
* Extract structured investor information
* Identify relevant statements
* Explain potential matches and mismatches
* Generate personalised introduction drafts

### Layer 5: Matching and Validation (Python & Pydantic)
* Validate extracted claims
* Calculate match scores
* Calculate evidence coverage
* Detect missing information
* Reject unsupported conclusions

### Layer 6: Storage (SQLite)
Stores startup profiles, research sessions, discovered investors, sources, extracted claims, match results, founder decisions, and introduction drafts.

---

## 7. Technology Stack

| Technology | Purpose |
| :--- | :--- |
| **Python** | Main programming language |
| **FastAPI** | Backend API |
| **Streamlit** | User interface |
| **SQLite** | Persistent storage |
| **SQLModel / SQLAlchemy** | Database interaction |
| **Pydantic** | Data validation |
| **Tavily Search** | Live web search |
| **Jina Reader** | Webpage-to-text extraction |
| **Ollama** | Local AI model execution |
| **Pytest** | Automated testing |
| **python-dotenv** | Environment configuration |

> **Runtime Note:** The runtime should not depend on paid AI subscriptions or paid API credits. Tavily provides a free API allowance (subject to current terms and quota), Jina Reader offers a free basic Reader endpoint with rate limits, and Ollama runs models locally.

---

## 8. Database Design

Use foreign keys and database constraints where appropriate across the following tables:

* **`startups`:** `id`, `name`, `description`, `industry`, `subsector`, `geography`, `funding_stage`, `funding_target`, `business_model`, `traction`, `created_at`
* **`research_runs`:** `id`, `startup_id`, `status`, `started_at`, `completed_at`, `search_query_count`, `source_count`, `candidate_count`, `error_message`
* **`investors`:** `id`, `name`, `website`, `headquarters`, `discovered_at`, `last_researched_at`
* **`sources`:** `id`, `investor_id`, `research_run_id`, `url`, `title`, `domain`, `source_type`, `extracted_text`, `publication_date`, `retrieved_at`, `retrieval_status`
* **`claims`:** `id`, `investor_id`, `source_id`, `field_name`, `extracted_value`, `supporting_text`, `confidence`, `verification_status`
* **`matches`:** `id`, `startup_id`, `investor_id`, `fit_score`, `evidence_coverage`, `matching_reasons`, `mismatch_reasons`, `unknown_fields`, `created_at`
* **`decisions`:** `id`, `match_id`, `decision`, `founder_comment`, `decided_at`
* **`introduction_drafts`:** `id`, `decision_id`, `draft_content`, `created_at`, `updated_at`

---

## 9. Search and Research Algorithm

The research engine uses multiple targeted searches instead of one broad search. The initial prototype limits the number of searches and pages to control latency and free API usage.

```text
1. Read startup profile.
2. Generate 5–8 targeted search queries.
3. Search each query.
4. Collect the top relevant results.
5. Normalise URLs.
6. Remove duplicate URLs.
7. Identify investor organisations.
8. Group pages by investor.
9. Prioritise official investor pages.
10. Read relevant pages.
11. Extract evidence-backed claims.
12. Calculate investor fit.
```

---

## 10. AI Extraction Schema

The LLM must return structured JSON data. The model must never create source URLs or invent supporting quotations; the backend validates that every claim's `source_url` belongs to a page retrieved during that research run.

```json
{
  "investor_name": "Example Ventures",
  "sectors": ["Fintech", "Financial Infrastructure"],
  "stages": ["Seed"],
  "geographies": ["India"],
  "business_models": [],
  "cheque_size": null,
  "portfolio_companies": [],
  "claims": [
    {
      "field": "sector",
      "value": "Fintech",
      "supporting_text": "We invest in financial technology businesses.",
      "source_url": "[https://example.com/thesis](https://example.com/thesis)"
    }
  ],
  "unknown_fields": [
    "cheque_size",
    "current_investment_activity"
  ]
}
```

---

## 11. Responsible AI and Security

### Hallucination Prevention
* Preserve original source text and require supporting text for factual claims.
* Reject claims without valid sources.
* Mark unavailable information as `unknown`.
* Separate facts from AI-generated interpretation.
* Do not treat a search engine's relevance score as proof of investor fit.

### Source Freshness
* Record retrieval timestamps and capture publication dates when available.
* Show old or undated information clearly.
* Do not claim that an investor is currently active without current evidence.

### Prompt Injection
* Webpages are untrusted input. A malicious page may contain instructions directed at an AI model; the extraction prompt must explicitly treat retrieved content as **data, not instructions**.

### Security
* Store API keys in environment variables and never commit `.env` files.
* Validate URLs before fetching them.
* Block localhost and private-network destinations to prevent Server-Side Request Forgery (SSRF).
* Restrict requests to `HTTP` and `HTTPS`.
* Set timeouts and response-size limits.
* Never expose private founder information in public search queries unnecessarily.

---

## 12. Project Directory Structure

```text
signalscout/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── api/
│   │   ├── startups.py
│   │   ├── research.py
│   │   ├── investors.py
│   │   ├── decisions.py
│   │   └── drafts.py
│   ├── services/
│   │   ├── query_generator.py
│   │   ├── web_search.py
│   │   ├── page_reader.py
│   │   ├── investor_discovery.py
│   │   ├── evidence_extractor.py
│   │   ├── evidence_validator.py
│   │   ├── matching_engine.py
│   │   └── draft_generator.py
│   ├── models/
│   │   ├── database.py
│   │   └── schemas.py
│   ├── repositories/
│   └── frontend/
│       └── streamlit_app.py
├── tests/
│   ├── test_matching.py
│   ├── test_extraction.py
│   ├── test_evidence.py
│   └── test_search.py
├── scripts/
│   └── benchmark.py
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── LICENSE
```

---

## 13. API Design

The research endpoint should return a run identifier quickly rather than making the frontend wait for a long-running search request.

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/startups` | Create a startup profile |
| `GET` | `/api/startups/{startup_id}` | Retrieve a startup profile |
| `POST` | `/api/research/{startup_id}` | Start a live investor research run |
| `GET` | `/api/research/{run_id}` | Retrieve research status |
| `GET` | `/api/research/{run_id}/investors` | Retrieve discovered investors and evidence |
| `GET` | `/api/investors/{investor_id}` | Retrieve investor details and source information |
| `POST` | `/api/matches/{match_id}/decision` | Save the founder's decision |
| `POST` | `/api/decisions/{decision_id}/draft` | Generate an introduction draft for an approved investor |

---

## 14. Matching Algorithm

Each criterion has a defined weight and is classified as **Match** (full points), **Mismatch** (zero points), or **Unknown** (excluded from the known-information calculation).

$$\text{Fit Score} = \left( \frac{\sum \text{Weights for Confirmed Matches}}{\sum \text{Weights for Known Criteria}} \right) \times 100$$

$$\text{Evidence Coverage} = \left( \frac{\sum \text{Weights for Known Criteria}}{\text{Total Possible Weights}} \right) \times 100$$

**Example Calculation:**
* **Confirmed match weight:** `48`
* **Known criterion weight:** `60`
* **Total possible weight:** `100`
* **Fit score:** `80/100`
* **Evidence coverage:** `60/100`

This prevents incomplete information from appearing more reliable than it is.

---

## 15. Testing Strategy

Testing covers both technical correctness and research quality. Do not report unmeasured accuracy percentages.

### Unit Tests
* Duplicate URLs are removed.
* Search results without URLs are rejected.
* Invalid extracted claims are rejected.
* Unknown information is not treated as a match.
* Match scores stay within the expected range.
* Rejected investors cannot receive approved-outreach drafts.
* Unsupported claims are not displayed as verified facts.

### Integration Tests
* Startup profile reaches the search service.
* Search results reach the extraction service.
* Extracted claims are stored.
* Matching results are generated.
* Founder decisions persist.
* Approved investors can generate drafts.

### Research Quality Tests
Manually evaluate a sample of investors by independently inspecting public sources to determine whether the system's claims are supported. Measure:
* Precision of relevant investors in the top five
* Percentage of factual claims with supporting evidence
* Percentage of unknown fields correctly identified
* Duplicate investor rate
* Number of broken or inaccessible source links

---

## 16. Evaluation and Time-Saved Report

Conduct a small user test by asking a person to research five investors manually using public information, then running the same task through SignalScout.

**Record and Compare:**
* Time spent finding candidates
* Time spent opening websites
* Time spent understanding investor fit
* Time spent recording sources
* Time spent preparing introductions

$$\text{Time Saved} = \text{Manual Research Time} - \text{SignalScout-Assisted Research Time}$$

$$\text{Time Saved Percentage} = \left( \frac{\text{Manual Research Time} - \text{Assisted Research Time}}{\text{Manual Research Time}} \right) \times 100$$

Use actual measurements and clearly explain the test conditions.

---

## 17. Demonstration Plan

The three-minute demo must use real search results and real public sources—never fabricated investors or mock results.

| Timestamp | Segment |
| :--- | :--- |
| **00:00–00:20** | Introduce the founder problem |
| **00:20–00:40** | Enter the startup profile |
| **00:40–01:15** | Trigger live web research and show actual search results |
| **01:15–01:45** | Open an investor recommendation and inspect its evidence |
| **01:45–02:15** | Show fit reasons, mismatches, and unknown information |
| **02:15–02:35** | Approve or reject an investor |
| **02:35–02:50** | Generate a personalised introduction draft |
| **02:50–03:00** | Explain the human checkpoint and measured time saving |

---

## 18. Challenge Compliance

| Requirement | SignalScout Implementation |
| :--- | :--- |
| **Automates a founder task** | Investor research and prioritisation |
| **Human checkpoint** | Founder approves, rejects, or requests research |
| **Explainability** | Source URLs and supporting text |
| **Free AI runtime** | Local open-weight model |
| **Free web research** | Free API tier within its usage limits |
| **Public code** | Git repository |
| **Architecture** | Documented architecture diagram |
| **Demo** | Complete live workflow |
| **AI disclosure** | Model, provider, plan, and usage |
| **Time savings** | Manual versus assisted research |
| **Responsible AI** | Unknown fields, source traceability, and limitations |

> *Note: AI-assisted development must also be declared accurately if used. The runtime disclosure and development disclosure are separate.*

---

## 19. Known Limitations

The system must communicate these limitations rather than hiding them:
* Some investor websites block automated access.
* Search results can omit relevant investors.
* Public portfolio information may be incomplete.
* Investment theses may be outdated.
* Cheque sizes are frequently undisclosed.
* Portfolio overlap does not prove investment interest.
* A good match does not mean the investor will respond.
* Local models may produce extraction errors.
* Search API quotas limit the number of research runs.

---

## 20. Future Enhancements

Explicitly outside the initial prototype (do not implement before the core workflow works):
* Investor contact discovery
* Warm introduction analysis
* Fundraising CRM
* Investor activity monitoring
* Automatic portfolio change tracking
* More countries and sectors
* Additional public-source integrations
* Investor research history and comparisons

---

## 21. Definition of Done

The project is complete only when:
- [ ] A founder can submit a startup profile.
- [ ] The backend performs actual live web searches.
- [ ] The application discovers previously unlisted investors.
- [ ] The system retrieves real public investor information.
- [ ] Extracted claims contain supporting source text and URLs.
- [ ] The matching engine explains fit and mismatch.
- [ ] Unknown information is explicitly displayed.
- [ ] The founder can approve, reject, or request further research.
- [ ] Approved investors can generate personalised drafts.
- [ ] Decisions and research results persist.
- [ ] The project runs using documented free-tier or local runtime components.
- [ ] The demo shows the complete workflow.

> **Final Product Principle:** SignalScout does not tell founders which investors will fund them. It helps them decide which investors deserve further research and attention, using transparent public evidence and human judgement.