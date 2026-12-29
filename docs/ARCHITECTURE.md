# Architecture and data model

## Domain entities
- **Institution**: university or research organisation.
- **Professor**: public professional profile and current recruitment classification.
- **Opportunity**: a specific advertised PhD, postdoctoral, or research-assistant role.
- **Evidence**: immutable observation supporting a recruitment or funding claim.
- **ResearchGroup** (planned): lab or research centre.
- **Publication** (planned): scholarly work linked through OpenAlex/Crossref identifiers.

## Important modelling decision
Recruitment status belongs to the professor profile as a current summary, but every change must be supported by a dated Evidence record. Opportunity records are separate because a vacancy can close while a professor remains open to enquiries.

## Ingestion pipeline
1. Register approved source and its permitted access method.
2. Fetch public pages/API records within rate limits and terms.
3. Store source metadata and retrieval timestamp.
4. Extract entities and candidate claims.
5. Resolve identities using ORCID, OpenAlex author IDs, institutional URLs, and conservative name matching.
6. Require evidence before changing recruitment status.
7. Queue ambiguous or high-impact changes for human review.
8. Expire stale evidence and recheck active claims.

## Deployment evolution
MVP: FastAPI + SQLite locally, PostgreSQL in deployment.
Scale: PostgreSQL + pgvector, worker queue, and dedicated search only when measured needs justify it.
