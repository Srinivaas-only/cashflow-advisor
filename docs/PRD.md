# Product Requirement Document (PRD)

**Project Name:** Cash Flow Advisor
**Version:** 0.1
**Team:** _TBD_
**Domain:** UMHackathon 2026 — Domain 2: AI for Economic Empowerment & Decision Intelligence

> This document follows the committee's PRD sample structure. Sections marked _[FILL]_ need team input before submission.

---

## 1. Project Overview

**Problem Statement:** Malaysian micro-SMEs (freelancers, small service businesses) make weekly cash-flow decisions on fragmented data — invoices in spreadsheets, expenses in banking apps, client commitments in WhatsApp. They lack analytical tools and make gut-feel decisions about which invoices to chase, which expenses to defer, and whether to take on new clients. The result: avoidable cash crunches, hours lost to manual reconciliation, and income left on the table.

**Target Domain:** AI-powered decision intelligence for personal and micro-business financial planning, aligned with Malaysia's SME digitalisation agenda.

**Proposed Solution Summary:** An AI-powered decision intelligence system. Users upload invoice and expense data (CSV) and paste recent client messages (free text). The GLM service layer reads structured and unstructured inputs together, reasons about payment risk using tone and payment history, and produces ranked, explainable recommendations.

## 2. Background & Business Objective

**Background of the Problem:** _[FILL — 2–3 sentences on the Malaysia SME context. Cite DOSM or SME Corp stats on cashflow as a leading cause of micro-business failure.]_

**Importance of Solving This Issue:** _[FILL — why now, what's at stake, who benefits.]_

**Strategic Fit / Impact:** Aligns with Domain 2's directive to use AI for economic empowerment. Demonstrates GLM as a reasoning engine that reads both structured financial data and unstructured client communication — a capability that cannot be reproduced by traditional rule-based software or by ML models alone.

## 3. Product Purpose

**3.1 Main Goal of the System:** Turn fragmented financial data into one clear, ranked action list the user can execute today, with an explanation for every recommendation.

**3.2 Intended Users (Target Audience):**

- Freelance designers, developers, photographers, writers
- Small service businesses (tutors, plumbers, caterers, consultants)
- Micro-SME owners with 0–3 employees
- Primary geography: Malaysia; language: English + colloquial Malay in messages

## 4. System Functionalities

**4.1 Description:** A web application with a FastAPI backend that exposes a `/recommend` endpoint. The backend ingests structured financial records + unstructured client messages, routes them through a dedicated GLM service layer, and returns a structured JSON response of ranked recommendations plus a cash-risk summary. The frontend renders results as actionable cards with reasoning traces.

**4.2 Key Functionalities:**

- **Ingestion:** Upload invoices and expenses as CSV; paste client messages as free text
- **Risk Scoring:** GLM assesses payment risk using payment history + message tone
- **Ranked Recommendations:** Prioritised actions with RM impact and confidence score
- **Reasoning Trace:** Every recommendation lists which data points informed it
- **Cash Risk Summary:** Projected shortfall + days until crunch + key drivers
- **Scenario Replay:** Pre-loaded demo scenarios for pitch video

### 4.3 AI Model & Prompt Design

**4.3.1 Model Selection:** Z.AI **`glm-4.6`** (via the OpenAI-compatible endpoint `https://api.z.ai/api/paas/v4/`). Chosen because:

- **Aligned with Claude Sonnet 4.6-class reasoning**, with competitive cost for structured-output tasks
- **Native JSON response format support** (`response_format={"type": "json_object"}`) — critical for our schema-strict pipeline
- **Thinking mode** available for deeper reasoning when needed
- **Bilingual strength** — handles Malay/English mixed text in client messages

Per the domain brief, any other reasoning model would disqualify the submission. If GLM were removed, the product cannot infer message tone, produce ranked recommendations, or generate natural-language explanations.

**4.3.2 Prompting Strategy:** **Few-shot with structured output**. We use one system prompt defining role + schema, followed by one worked example (see `backend/app/prompts/cash_flow_prompts.py`). Few-shot beats zero-shot here because the JSON schema has ≥10 fields per recommendation and GLM needs one concrete demonstration to lock the format. Not agentic — single-turn reasoning is sufficient; multi-step adds latency without accuracy gains for this task size.

**4.3.3 Context & Input Handling:**

- **Maximum input size:** 12,000 characters of serialised JSON (env-tunable via `GLM_MAX_INPUT_CHARS`)
- **Truncation policy:** tail-keep — we preserve the most recent invoices/messages because cash-flow decisions are present-tense
- **Validation:** Pydantic request schema rejects malformed payloads at the API boundary before reaching GLM
- **Escalation:** For inputs above the limit, user is shown a note in the response that data was truncated

**4.3.4 Fallback & Failure Behavior:**

- **Transient failures** (timeout, rate limit, 5xx): exponential-backoff retry, up to 3 attempts (tenacity)
- **Unparseable JSON output:** strip `​```json` fences and retry parse; on second failure, return `ok=false` with `error="unparseable_output"`
- **Schema mismatch** (GLM returns wrong field types): caught in `CashFlowService`, surfaced as `ok=false` with `error="schema_mismatch"`
- **Frontend fallback:** UI displays a friendly error banner with retry button; no 500s are ever shown to the user
- **Cost control:** identical queries within 1 hour return cached results

## 5. User Stories & Use Cases

**User Stories:**

1. As a freelance designer, I want to upload my invoice CSV and paste my latest WhatsApp replies, so that I get a ranked list of who to chase first.
2. As a small cafe owner, I want to see a projection of cash crunch days, so that I can defer non-urgent expenses before they hurt me.
3. As a tutor running a side business, I want each recommendation explained in plain English, so that I can trust it enough to act on it.

**Use Cases:**

- **Chase-Priority Flow:** User uploads → GLM ranks → User picks action → (future: send chase message)
- **Expense-Deferral Flow:** User uploads upcoming expenses → GLM flags which can wait → User approves deferrals
- **New-Client Decision Flow:** _[FILL — out of MVP scope, mention in Future Enhancements]_

## 6. Features Included (Scope Definition)

- Upload/ingest invoices and expenses
- Paste client messages (unstructured)
- `/recommend` endpoint returning structured JSON
- 3 demo scenarios (healthy, moderate, crunch)
- Reasoning trace shown per recommendation
- Cash risk summary with projected shortfall
- Graceful GLM failure fallback

## 7. Features Not Included (Scope Control)

- Automated sending of chase messages (future)
- Bank / payment gateway integration (future)
- Multi-user / team accounts (future)
- Mobile app (web-only for MVP)
- Scheduled re-analysis / alerts (future)
- ML-based payment delay prediction as a replacement for GLM — **intentionally excluded**; GLM's role is non-removable

## 8. Assumptions & Constraints

**LLM Cost Constraint:** Estimated average session uses ~2,000 input tokens + ~800 output tokens = ~2,800 tokens/call. With GLM-4.6 pricing, this is well under RM0.10 per analysis. To keep costs bounded:

- Identical queries cached for 1 hour (`GLM_CACHE_TTL_SECONDS`)
- `max_tokens=1500` cap on output
- Input truncation at 12,000 chars

**Technical Constraints:**

- Sqlite in development; Postgres-ready via SQLAlchemy for production
- English + basic Malay only (GLM handles both natively)
- No real banking/financial API integration in MVP

**Performance Constraints:**

- Target P95 `/recommend` latency: < 8 seconds (GLM round-trip dominant)
- Frontend loading state shown during GLM call

**User Input Constraints:**

- Requires user-supplied CSVs; no scraping or bank integration
- Client messages limited to 2,000 chars each, 50 messages per request

## 9. Risks & Questions Throughout Development

- **GLM hallucination on amounts:** Mitigated by prompt rule "never invent invoice numbers or amounts" + frontend shows raw data alongside recommendations
- **Mixed Malay/English message handling:** GLM-4.6 handles this natively; test coverage includes bilingual prompts
- **Token cost scaling:** Caching + truncation keep cost bounded; monitor via `GLM_MAX_INPUT_CHARS`
- **Demo-day GLM API availability:** Cache key demo scenarios locally; fallback to last cached response
