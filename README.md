# PhDCompass

**A global, evidence-first discovery platform for academic supervisors and research opportunities.**

PhDCompass helps researchers discover scholars and institutions, explore research fit, and investigate potential PhD opportunities using traceable public evidence.

## Core principles
- Researcher discovery and recruitment verification are separate workflows.
- An OpenAlex author is not automatically a professor or PhD supervisor.
- Recruitment status defaults to `unknown`; it is not the same as `not_currently_recruiting`.
- Every recruitment claim must have a source URL, observation date, and verification state.
- Expired opportunities remain auditable but are not presented as active.
- Public professional information only; respect source terms, robots policies, licences, and rate limits.

## Current MVP
- FastAPI backend with SQLAlchemy data models.
- OpenAlex author discovery and researcher profile endpoints, including recent indexed works.
- Next.js server-side OpenAlex proxy for Vercel deployments; API credentials remain server-side.
- Researcher and institution metadata including ORCID, topics, publication/citation counts, and last-known affiliations.
- Local curated professor and opportunity search endpoints.
- Next.js UI with global discovery, recent-publication profiles, and curated database modes.
- Evidence and data policies, Docker, and GitHub Actions CI.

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

## Deploy the frontend on Vercel
- Set **Root Directory** to `frontend`.
- Add `OPENALEX_API_KEY` as a server-side environment variable. Do not prefix it with `NEXT_PUBLIC_`.
- Optionally add `OPENALEX_MAILTO` as a contact email.
- Set `NEXT_PUBLIC_API_URL` to the deployed FastAPI base URL if you want the curated PhDCompass records mode to work. OpenAlex discovery and profiles are served by the Next.js API routes and do not require the FastAPI service.

## OpenAlex discovery
- Search: `GET /api/authors?search=natural%20language%20processing&per_page=20&country_code=GB`
- Profile: `GET /api/authors/A1234567890?works_limit=10`

The Next.js routes proxy OpenAlex requests server-side. The FastAPI equivalents remain available:
- `GET /api/v1/discovery/openalex/authors`
- `GET /api/v1/discovery/openalex/authors/{author_id}`

See [OpenAlex integration notes](docs/OPENALEX_INTEGRATION.md).

## Recruitment status
- `actively_recruiting`: a current official source explicitly advertises recruitment.
- `welcomes_enquiries`: an official source explicitly invites prospective PhD enquiries.
- `advertised_position`: a specific open position with a source and deadline/status.
- `not_currently_recruiting`: an explicit current statement from an authoritative source.
- `unknown`: insufficient or stale evidence.

Never infer recruitment from publications, grants, lab size, or general research activity.

## Repository layout
```text
backend/       FastAPI API, SQLAlchemy models, schemas, OpenAlex adapter
frontend/      Next.js search interface and server-side API routes
data/          JSON Schema and synthetic seed records
docs/          architecture, data policy, OpenAlex integration
.github/       CI workflow
```

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/DATA_POLICY.md](docs/DATA_POLICY.md).
