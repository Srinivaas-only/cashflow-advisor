# System Analysis Document (SAD)

**Project:** Cash Flow Advisor
**Version:** 0.1
**Team:** _TBD_

> Follows the committee's SAD sample structure. Sections marked _[FILL]_ need team input.

---

## Introduction

Cash Flow Advisor is the strategic solution to the fragmented-decision problem outlined in the PRD. Malaysian micro-SMEs cannot make timely cash-flow decisions because their data lives in incompatible formats (CSVs, bank apps, WhatsApp). This system brings structured and unstructured data through a single GLM-powered reasoning layer and returns ranked, explainable actions.

## Purpose

This document describes the technical scope and design decisions behind Cash Flow Advisor:

- **Architecture:** Two-tier web app (Next.js frontend, FastAPI backend) with GLM as a dedicated service layer
- **Data Flows:** CSV + text input → API → GLM Service Layer → Z.AI GLM → structured JSON → rendered UI
- **Model Process:** End-to-end from upload through recommendation ranking to reasoning trace
- **Role of Reference:** Serves as the blueprint for all backend developers, frontend engineers, and QA staff

## Background

Earlier manual workflows: freelancers track invoices in Excel, check bank balance, eyeball WhatsApp for delay signals, decide. Time cost: 2–4 hours/week. Error cost: one missed chase = RM1,000+ delayed. This system compresses that workflow to under 15 minutes with higher accuracy.

**Changes in Major Architectural Components:**

- New capability: GLM-powered reasoning over mixed structured + unstructured input
- New capability: explanation-first UI (reasoning is first-class, not hidden)

## Target Stakeholders

| Stakeholder | Role | Expectations |
| --- | --- | --- |
| Freelancer / Micro-SME | End user — uploads data, acts on recommendations | Plain-language, honest reasoning, works in < 15 min |
| Developer | Builds + maintains | Clear API contracts, typed schemas, testable services |
| QA | Validates behaviour | Defined scope, request/response formats, edge-case coverage |
| Judging Panel | Evaluates submission | GLM is architecturally central, clean code, works end-to-end |

## System Architecture & Design

### High-Level Architecture Overview

| Type | Details |
| --- | --- |
| System | Web application (desktop-first responsive) |
| Architecture | Two-tier: Next.js frontend ⇄ FastAPI backend |
| Deployment | Dev: local Docker Compose; Prod-ready: Vercel (frontend) + Railway/Fly.io (backend) |

Cash Flow Advisor is structured as a client-server web application with two types of clients (browser-based dashboard now; mobile-responsive in future). The browser talks to a FastAPI backend via REST. The backend hosts:

1. **Request routers** (`/api/v1/*`)
2. **Business services** (`CashFlowService`)
3. **GLM service layer** (`GLMService`) — the core reasoning engine
4. **Persistence layer** (SQLite in dev, Postgres-ready)

### LLM as Service Layer

The architecture treats GLM as a **dedicated service layer**, not a scattered module. The `GLMService` class owns:

- Prompt construction (system prompt + few-shot + user payload)
- Input guardrails (truncation, validation)
- API invocation (Z.AI GLM endpoint via OpenAI SDK)
- Response parsing (JSON with fence-stripping)
- Retry logic (tenacity, 3 attempts with exponential backoff)
- Fallback behaviour (typed error responses, never 500s)
- Caching (1-hour LRU on identical queries)

### Dependency Diagram

```
                       [Browser]
                           │
                      HTTPS (JSON)
                           │
                  ┌────────▼────────┐
                  │  FastAPI App    │
                  │  /api/v1/*      │
                  └────────┬────────┘
                           │
                  ┌────────▼────────┐
                  │ CashFlowService │  ← business orchestration
                  └────────┬────────┘
                           │
                  ┌────────▼────────┐
                  │   GLMService    │  ← core reasoning
                  │  ├─ Guardrails  │
                  │  ├─ Prompts     │
                  │  ├─ LRU Cache   │
                  │  └─ Retry       │
                  └────────┬────────┘
                           │
                  HTTPS (OpenAI SDK)
                           │
                  ┌────────▼────────┐
                  │   Z.AI GLM API  │
                  │  glm-4.6 model  │
                  └─────────────────┘
```

**Context construction:** The system prompt (role + schema + rules) is prepended to a single-example few-shot, followed by the user payload JSON-serialised into a "DATA:" block. Max context enforced at 12,000 chars via `InputGuardrail.truncate`, preserving the tail (most recent data).

**Token limits enforcement:** `glm_max_input_chars = 12000` in config. Exceeded input is truncated (not rejected) and a note is added to the user content so GLM is aware.

**Major API calls:**

- Browser → `POST /api/v1/recommend` (with invoice/expense/message payload)
- Backend → Z.AI `POST /chat/completions` (model=glm-4.6, response_format=json_object)
- Backend → SQLite/Postgres (recommendation log, optional)

### Sequence Diagram — "Run Cash Flow Analysis"

```
User        Frontend         Backend        GLMService        Z.AI GLM
 │              │                │               │                │
 │ clicks "Run" │                │               │                │
 ├─────────────►│                │               │                │
 │              │ POST /recommend│               │                │
 │              ├───────────────►│               │                │
 │              │                │ build payload │                │
 │              │                ├──────────────►│                │
 │              │                │               │ cache check    │
 │              │                │               │ miss → call API│
 │              │                │               ├───────────────►│
 │              │                │               │                │ reason
 │              │                │               │                │ + JSON
 │              │                │               │◄───────────────┤
 │              │                │               │ parse + cache  │
 │              │                │◄──────────────┤                │
 │              │                │ shape to resp │                │
 │              │◄───────────────┤               │                │
 │ sees results │                │               │                │
 │◄─────────────┤                │               │                │
```

### Technological Stack

- **Frontend:** Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS, Lucide icons
- **Backend:** Python 3.11, FastAPI, Pydantic v2, SQLAlchemy
- **GLM client:** OpenAI SDK 1.x pointed at Z.AI base URL
- **Database:** SQLite (dev) → Postgres (prod)
- **Testing:** pytest (backend), Next.js `npm run build` + type-check (frontend)
- **CI:** GitHub Actions (lint + test on every push)

### Key Data Flows

**Data Flow Diagram (DFD):**

```
[User] ──uploads──> [Frontend] ──POST──> [API Router]
                                              │
                                              ▼
                                     [CashFlowService]
                                              │
                                 ┌────────────┴────────────┐
                                 ▼                         ▼
                          [GLMService]              [DB: invoice log]
                                 │                         │
                                 ▼                         │
                          [Z.AI GLM API]                   │
                                 │                         │
                                 ▼                         │
                          [parsed JSON]                    │
                                 │                         │
                                 └─────────┐     ┌─────────┘
                                           ▼     ▼
                                    [Response shaping]
                                           │
                                           ▼
                                       [Frontend]
                                           │
                                           ▼
                                         [User]
```

### Normalised Database Schema (3NF)

_[FILL — add ERD. Starter entities below.]_

- **users** (id, email, created_at)
- **invoices** (id, user_id FK, client, amount_rm, issued, due, status)
- **expenses** (id, user_id FK, item, amount_rm, due)
- **messages** (id, user_id FK, client, date, text)
- **recommendations** (id, user_id FK, session_id, action, target, priority, impact_rm, confidence, reasoning, created_at)

## Functional Requirements & Scope

### Minimum Viable Product (3 core features)

| # | Feature | Description |
| --- | --- | --- |
| 1 | Ranked Recommendations | Upload invoices/expenses + paste messages → get prioritised actions with RM impact |
| 2 | Reasoning Trace | Every recommendation shows which data points it used and plain-language reasoning |
| 3 | Cash Risk Summary | Projected shortfall, days until crunch, key drivers — at a glance |

### Non-Functional Requirements

| Quality | Requirement | Implementation |
| --- | --- | --- |
| Scalability | Handle 50 concurrent users | Stateless backend, horizontal scaling ready |
| Reliability | 99% uptime on `/recommend` | Retry on transient GLM errors, graceful fallback |
| Maintainability | New prompt edits without code changes | Prompts in dedicated module, env-tunable params |
| Token Latency | P95 GLM call < 8s | Cached repeated queries; `max_tokens=1500` cap |
| Cost Efficiency | < RM0.10 per session | 1hr cache TTL, input truncation at 12k chars |

### Out of Scope / Future Enhancements

- In-app chase message sender (Twilio/WhatsApp Business API)
- Automated scheduled re-analysis with email alerts
- Bank API integration (Open Banking, FPX)
- Multi-currency
- Team accounts / role-based access

## Monitoring, Evaluation, Assumptions & Dependencies

### Technical Evaluation

- **Grayscale Rollout & A/B Testing:** _[FILL — state rollout plan, e.g. 10% of users see new prompt version first]_
- **Emergency Rollback & Golden Release:** If GLM output quality regresses, env var flips model version and redeploys previous prompt set within 5 minutes
- **Priority Matrix:**
  - P0: `/recommend` endpoint down or > 20% failure rate → rollback immediately
  - P1: GLM cost spike > 2× baseline → tighten cache TTL
  - P2: UI bugs that don't block flow → next release

### Monitoring

- Backend: structured logs on every GLM call (latency, tokens, cache hit/miss)
- Alert on error rate > 5% over 5 minutes (future)
- GLM spend tracked daily against budget

### Assumptions

- Users have stable internet during a session
- Users have their invoice/expense data in CSV or can copy-paste
- Z.AI GLM API is available and within rate limits

### External Dependencies

| Tool | Purpose | Risk |
| --- | --- | --- |
| Z.AI GLM API | Core reasoning engine — without this, product cannot function | **High** — rate limits or downtime block all recommendations. Mitigation: cache, retry, graceful error UI |
| OpenAI SDK | GLM API client (Z.AI is OpenAI-compatible) | Low — well-maintained library |
| Next.js / Vercel | Frontend hosting | Low |
| Postgres (future) | Persistence | Low |

## Project Management & Team Contributions

### Project Timeline (10-day sprint)

- **Day 0–1:** Scope lock, repo setup, GLM API key, skeleton stubs
- **Day 2:** Dataset, first working endpoint, one UI screen
- **Day 3–5:** 3 MVP features end-to-end
- **Day 6:** Integration + error handling + tests
- **Day 7:** Documentation sprint
- **Day 8:** Pitch deck + demo script
- **Day 9:** Record video + submit

### Team Members Role

_[FILL — names and allocated features]_

### Recommendations

- Consider Redis for cache in production (session persistence across restarts)
- Add OpenTelemetry if scaling beyond hackathon
