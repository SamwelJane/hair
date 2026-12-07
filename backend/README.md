# Hiar Business API

FastAPI backend. See `/docs` (this repo's root) and `backend/app/` for structure:
`core/` config+security+RBAC deps, `db/` SQLAlchemy session, `models/` ORM models,
`schemas/` Pydantic schemas, `services/` business logic (pricing, orders, payments,
notifications), `integrations/` third-party clients, `routers/` HTTP endpoints,
`worker/` arq background jobs.

## Local dev

```bash
python -m venv .venv
.venv/Scripts/activate   # or source .venv/bin/activate on macOS/Linux
pip install -e ".[dev]"
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

After the legal-document migration, create the first-pass market editions with
`python -m app.scripts.seed_legal_draft_templates`. This command creates only
unpublished drafts for the global interim edition and configured active
markets. Review the country copy and source links in **Admin → Legal Documents**
before publishing; until a global edition is approved, customers see an
unavailable message for markets without a published country edition.

Supplier notifications (new order / status change) go through an arq job
queue, not straight to Twilio/Resend - run the worker alongside the API or
those notifications just sit in Redis unsent:

```bash
arq app.worker.worker.WorkerSettings
```

See the root [`README.md`](../README.md#deployment-runbook) for the full
production deployment runbook.
The provider-neutral launch gate checklist is in
[`docs/PRODUCTION_READINESS.md`](../docs/PRODUCTION_READINESS.md).

## Tests

```bash
pytest
```
