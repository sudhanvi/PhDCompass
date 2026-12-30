# OpenAlex researcher discovery and profiles

PhDCompass uses the public OpenAlex API to discover scholarly author records and enrich selected researchers with a bounded list of recent works.

## Search
`GET /api/v1/discovery/openalex/authors?search=natural%20language%20processing&country_code=GB`

Parameters: `search` is required (2–120 characters); `per_page` is 1–25 (default 20); `country_code` is an optional two-letter code such as `GB`, `US`, `IN`, or `AU`.

## Researcher profile
`GET /api/v1/discovery/openalex/authors/A1234567890?works_limit=10`

The ID must match the OpenAlex author identifier form `A[digits]`. The response contains the normalized researcher record and up to 25 recent indexed works, including available title, publication date/year, DOI, type, venue, landing page, citation count and a short author list.

## Interpretation and limitations
- An OpenAlex author record is not proof of professorship, PhD-supervisor eligibility, or active recruitment.
- Recruitment status remains `unknown` for OpenAlex-only records.
- Publications, citations, topics and affiliations are research-discovery signals only; never convert them into a recruitment claim.
- Recruitment must be verified separately using dated evidence from official university, lab, project or position pages.
- Search and profile responses are not automatically persisted as curated records.
- Profile enrichment is capped at 25 works per request to limit upstream load.

## Configuration
No API key is required for basic public API use. Set `OPENALEX_MAILTO` to an optional contact email for polite API identification.

## Upstream API
- https://docs.openalex.org/api-entities/authors
- https://docs.openalex.org/api-entities/works


## Next.js / Vercel deployment

The frontend also exposes server-side proxy routes:
- `GET /api/authors?search=...`
- `GET /api/authors/{author_id}?works_limit=10`

These routes call OpenAlex from the server, so the browser never receives the API key. Configure `OPENALEX_API_KEY` in the frontend hosting environment (for example, Vercel). Do not use a `NEXT_PUBLIC_` prefix for this secret. `OPENALEX_MAILTO` is optional.

The curated local database mode still uses the FastAPI backend. For a Vercel deployment, configure `NEXT_PUBLIC_API_URL` to the public base URL of that backend. If it is not configured, the frontend displays an explanatory error instead of attempting to call localhost from a visitor's browser.
