# Cash Flow Advisor — Micro-SME Decision Intelligence

> **UMHackathon 2026 · Domain 2 — AI for Economic Empowerment & Decision Intelligence**

An AI-powered decision intelligence system that helps micro-SMEs (freelancers, small service businesses) make smarter cash-flow decisions. Users upload invoice data and paste client messages; the system uses **Z.AI's GLM** as its reasoning engine to flag cash risk, recommend which invoices to chase first, and explain every decision in plain language.

**Without GLM, this product cannot generate meaningful insights.** GLM is the reasoning brain, not a cosmetic chatbot layer.

---

## Team

| Name | Role |
| --- | --- |
| _TBD_ | Team Lead / PM |
| _TBD_ | Backend / GLM Engineer |
| _TBD_ | Frontend / UI |
| _TBD_ | Data / ML |
| _TBD_ | QA / DevOps |

## Problem

Freelancers and micro-SME owners in Malaysia routinely lose sleep over cash flow. They have:

- **Fragmented data** — invoices in spreadsheets, expenses in banking apps, client commitments buried in WhatsApp
- **No analytical capability** — they're designers, plumbers, tutors, not finance people
- **Gut-feel decisions** — "should I take this new client?", "which customer do I chase first?", "can I afford this purchase?"

The cost: avoidable cash crunches, late fees, over-commitment, and hours lost every week reconciling data.

## Solution

Upload invoices (CSV) + expenses (CSV) + paste recent client messages (free text). The GLM service layer:

1. **Reads** structured financial data and unstructured message history together
2. **Reasons** about risk: who's historically slow to pay, who's signalling delay, which expense can wait
3. **Recommends** specific actions ranked by impact (e.g., "Chase Invoice #042 today — 65% risk of 30+ day delay based on client tone")
4. **Explains** every recommendation with the data points it used, so the user can accept, reject, or learn

## Quantifiable impact (target)

- **Time saved:** ~3 hrs/week previously spent on manual cash-flow review → &lt;15 minutes
- **Cash crunch days avoided:** 5–10 per quarter by earlier chase + expense deferral
- **Revenue protected:** early warning on at-risk invoices

## Architecture

```
[Next.js Frontend]
      ↓ HTTPS
[FastAPI Backend]
      ├── PostgreSQL (invoices, expenses, recommendations, feedback)
      │
      ├── GLM Service Layer  ← CORE
      │     ├─ Prompt Builder
      │     ├─ Input Guardrails (truncate, chunk, validate)
      │     ├─ Z.AI GLM API (glm-4.6)
      │     ├─ Response Parser (structured JSON)
      │     └─ Cache / Retry / Fallback
      │
      └── ML Utilities (optional: payment-delay risk scoring via XGBoost)
```

**Why GLM is central:** removing it breaks recommendation generation, tone analysis of client messages, and natural-language explanations. ML alone cannot explain decisions or interpret unstructured text.

## Quick start

### Prerequisites

- Python 3.11+
- Node.js 20+
- A Z.AI API key — sign up at <https://z.ai> and generate one in the API Keys page

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # then edit .env and paste your Z.AI key
uvicorn app.main:app --reload
```

API runs at <http://localhost:8000>. Interactive docs at <http://localhost:8000/docs>.

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local  # set NEXT_PUBLIC_API_URL
npm run dev
```

App runs at <http://localhost:3000>.

### Generate synthetic data (for demo)

```bash
cd scripts
python generate_synthetic_data.py --out ../data/
```

## Project layout

```
cashflow-advisor/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI entrypoint
│   │   ├── config.py              # settings, env loading
│   │   ├── services/
│   │   │   ├── glm_service.py     # ← the core GLM integration
│   │   │   ├── cashflow_service.py
│   │   │   └── cache.py
│   │   ├── models/                # Pydantic request/response schemas
│   │   ├── routers/               # REST endpoints
│   │   ├── prompts/               # GLM prompt templates
│   │   └── utils/
│   └── tests/
├── frontend/                      # Next.js 14, App Router, TypeScript
├── data/                          # synthetic CSV samples
├── docs/                          # PRD, SAD, QA docs (submission artefacts)
├── scripts/                       # data generation, demo helpers
└── .github/workflows/             # CI: lint + tests on push
```

## Documentation

- [Product Requirement Document](docs/PRD.md) *(fill in before submission)*
- [System Analysis Document](docs/SAD.md) *(fill in before submission)*
- [QA Testing Documentation](docs/QA_TESTING.md) *(fill in before submission)*

## References & attribution

- **Z.AI GLM** — reasoning engine (glm-4.6). Docs: <https://docs.z.ai>
- **FastAPI** — backend framework
- **Next.js** — frontend framework
- **Synthetic data** generated for demo purposes; no real customer data used

AI tool usage disclosure: GitHub Copilot / Claude / Cursor were used to assist development. All architectural decisions and prompt design are original team work.

## License

MIT — see [LICENSE](LICENSE).
