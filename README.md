# PhDCompass

**A global, evidence-first discovery platform for academic supervisors and research opportunities.**

PhDCompass helps PhD applicants, prospective supervisors, research assistants, and researchers discover academic people and opportunities using traceable public evidence.

## Core principles
- Recruitment status is evidence-backed, never inferred from publication activity alone.
- `unknown` is a valid status; it is not the same as `not_currently_recruiting`.
- Every claim stores its source URL, observation date, and verification state.
- Public professional information only; respect source terms, robots policies, and rate limits.
- Expired opportunities remain auditable but are not presented as active.

## MVP scope
- Professor, institution, opportunity, and evidence records.
- Search/filter API for people and opportunities.
- Recruitment status taxonomy and evidence confidence.
- Searchable web interface.
- Seed dataset containing only clearly-labelled synthetic examples.

## Quick start

Start the API:
```bash
docker compose up --build
```
API: http://localhost:8000  
Interactive docs: http://localhost:8000/docs  
Health: http://localhost:8000/health

Start the frontend in a second terminal:
```bash
cd frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```
Web app: http://localhost:3000

SQLite is used for frictionless local development. Set `DATABASE_URL` to PostgreSQL for deployment.

## Recruitment status
- `actively_recruiting`: a current official source explicitly advertises recruitment.
- `welcomes_enquiries`: an official source explicitly invites prospective PhD enquiries.
- `advertised_position`: a specific open position with a source and deadline/status.
- `not_currently_recruiting`: an explicit current statement from an authoritative source.
- `unknown`: insufficient or stale evidence.

Do not change `unknown` to `actively_recruiting` based only on recent papers, grants, or an active lab.

## Confidence
Confidence describes evidence quality, not the probability that a professor will accept a particular applicant:
- `high`: current official university/lab announcement explicitly confirms the claim.
- `medium`: credible official source, but scope or recency is incomplete.
- `low`: indirect or stale evidence; display as needing review.

## Repository layout
```text
backend/       FastAPI API, SQLAlchemy models, schemas
frontend/      Next.js search interface
data/          JSON Schema and synthetic seed records
docs/          architecture and data policy
.github/       CI workflow
```

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/DATA_POLICY.md](docs/DATA_POLICY.md).
