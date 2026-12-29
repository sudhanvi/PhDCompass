# OpenAlex researcher discovery

PhDCompass uses the OpenAlex Authors API as a discovery source for scholarly identities, affiliations, and research topics.

## Endpoint
`GET /api/v1/discovery/openalex/authors?search=machine%20learning&per_page=20&country_code=GB`

Parameters:
- `search` (required): name, institution, or research keyword; 2–120 characters.
- `per_page` (optional): 1–25; defaults to 20.
- `country_code` (optional): ISO 3166-1 alpha-2 country code.

## Data returned
OpenAlex author ID, display name, ORCID (when available), works count, citation count, last-known institutions, country code, and research topics.

## Important limitations
- An OpenAlex author is not necessarily a professor or eligible PhD supervisor.
- Affiliation is the last-known affiliation supplied by OpenAlex and may be outdated.
- Citation and publication counts are descriptive signals, not quality rankings.
- OpenAlex does not establish whether a researcher is accepting students, has funding, or can supervise at a particular institution.
- Recruitment status is therefore always returned as `unknown` by this connector.
- Results are live discovery responses and are not automatically saved to the PhDCompass database.

## API etiquette
Use the OpenAlex API politely, keep result pages small, and configure `OPENALEX_MAILTO` with a monitored contact address for the polite pool. Review the current OpenAlex API documentation and terms before production deployment.
