"""OpenAlex author discovery adapter.

Discovery results are deliberately not persisted as professor records. OpenAlex
identifies scholarly authors; it does not verify academic rank or recruitment.
"""
from typing import Any
import httpx

OPENALEX_AUTHORS_URL = "https://api.openalex.org/authors"
SELECT_FIELDS = ",".join([
    "id", "display_name", "orcid", "works_count", "cited_by_count",
    "last_known_institutions", "topics", "summary_stats"
])

class OpenAlexError(RuntimeError):
    """Raised when the upstream OpenAlex API cannot provide a valid response."""

def _institution_country(institutions: list[dict[str, Any]]) -> str | None:
    for institution in institutions:
        country = institution.get("country_code")
        if country:
            return country
    return None

def normalize_author(record: dict[str, Any]) -> dict[str, Any]:
    institutions = record.get("last_known_institutions") or []
    if not isinstance(institutions, list):
        institutions = []
    topics = record.get("topics") or []
    if not isinstance(topics, list):
        topics = []
    return {
        "openalex_id": record.get("id"),
        "full_name": record.get("display_name") or "Unknown author",
        "orcid": record.get("orcid"),
        "works_count": record.get("works_count") or 0,
        "cited_by_count": record.get("cited_by_count") or 0,
        "country_code": _institution_country(institutions),
        "institutions": [
            {
                "openalex_id": item.get("id"),
                "name": item.get("display_name"),
                "country_code": item.get("country_code"),
                "ror": item.get("ror"),
                "type": item.get("type"),
            }
            for item in institutions
        ],
        "research_topics": [
            {
                "openalex_id": item.get("id"),
                "name": item.get("display_name"),
                "score": item.get("score"),
            }
            for item in topics[:8]
        ],
        "profile_url": record.get("id"),
        "source": "OpenAlex",
        "recruitment_status": "unknown",
        "recruitment_note": "OpenAlex does not provide verified PhD recruitment status.",
    }

async def search_openalex_authors(
    search: str,
    per_page: int = 20,
    country_code: str | None = None,
    mailto: str | None = None,
) -> dict[str, Any]:
    params: dict[str, Any] = {
        "search": search,
        "per-page": per_page,
        "select": SELECT_FIELDS,
    }
    if country_code:
        params["filter"] = f"last_known_institutions.country_code:{country_code.upper()}"
    if mailto:
        params["mailto"] = mailto

    headers = {"User-Agent": "PhDCompass/0.1 (academic researcher discovery)"}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0), headers=headers) as client:
            response = await client.get(OPENALEX_AUTHORS_URL, params=params)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise OpenAlexError("OpenAlex is temporarily unavailable. Please try again.") from exc

    results = payload.get("results", [])
    if not isinstance(results, list):
        raise OpenAlexError("OpenAlex returned an unexpected response.")
    return {
        "source": "OpenAlex",
        "count": len(results),
        "total_count": (payload.get("meta") or {}).get("count"),
        "results": [normalize_author(item) for item in results],
        "notice": "Researcher discovery only. Recruitment status remains unknown until verified against an official source.",
    }
