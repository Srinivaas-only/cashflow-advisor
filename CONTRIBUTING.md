# Contributing

## Branching

- `main` — stable, submission-ready. Protected. Only merge via PR.
- `develop` — active integration branch.
- `feat/<name>` — one per feature (e.g. `feat/glm-service`, `feat/upload-ui`).
- `fix/<name>` — bug fixes.

## Commit style

Use short, imperative subjects. Group by prefix:

```
feat(backend): add /recommend endpoint
fix(frontend): handle empty recommendations
docs: draft PRD section 4.3
test: cover JSON fence stripping
chore: pin requirements
```

## Before pushing

**Backend:**
```bash
cd backend
ruff check app/ tests/
pytest tests/ -v
```

**Frontend:**
```bash
cd frontend
npm run type-check
npm run lint
```

## PRs

- One feature per PR
- Describe what + why (not how — the diff shows how)
- Link to Jira/GitHub issue if applicable
- Require 1 reviewer before merge

## Secrets

- `.env` is gitignored. Never commit your Z.AI API key.
- If you accidentally commit one, rotate it immediately in the Z.AI dashboard.

## Documentation changes

Treat `docs/PRD.md`, `docs/SAD.md`, `docs/QA_TESTING.md` as submission artefacts. Merge doc PRs with the same care as code — these are 10% + 5% + 5% of your judging score.
