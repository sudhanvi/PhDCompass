"""OpenAlex author discovery and profile enrichment adapter."""
from typing import Any
import httpx

OPENALEX_API = "https://api.openalex.org"
OPENALEX_AUTHORS_URL = f"{OPENALEX_API}/authors"
SELECT_FIELDS = ",".join(["id", "display_name", "orcid", "works_count", "cited_by_count", "last_known_institutions", "topics", "summary_stats"])
WORK_FIELDS = ",".join(["id", "title", "publication_year", "publication_date", "doi", "type", "authorships", "primary_location", "cited_by_count"])


class OpenAlexError(RuntimeError):
    """Raised when OpenAlex cannot provide a valid response."""


class OpenAlexNotFound(OpenAlexError):
    """Raised when an author identifier does not exist."""


def _institution_country(institutions: list[dict[str, Any]]) -> str | None:
    for institution in institutions:
        if institution.get("country_code"):
            return institution["country_code"]
    return None


def normalize_author(record: dict[str, Any]) -> dict[str, Any]:
    institutions = record.get("last_known_institutions") or []
    topics = record.get("topics") or []
    if not isinstance(institutions, list):
        institutions = []
    if not isinstance(topics, list):
        topics = []
    return {
        "openalex_id": record.get("id"),
        "full_name": record.get("display_name") or "Unknown author",
        "orcid": record.get("orcid"),
        "works_count": record.get("works_count") or 0,
        "cited_by_count": record.get("cited_by_count") or 0,
        "country_code": _institution_country(institutions),
        "institutions": [{"openalex_id": x.get("id"), "name": x.get("display_name"), "country_code": x.get("country_code"), "ror": x.get("ror"), "type": x.get("type")} for x in institutions],
        "research_topics": [{"openalex_id": x.get("id"), "name": x.get("display_name"), "score": x.get("score")} for x in topics[:8]],
        "profile_url": record.get("id"),
        "source": "OpenAlex",
        "recruitment_status": "unknown",
        "recruitment_note": "OpenAlex does not provide verified PhD recruitment status.",
    }


def normalize_work(record: dict[str, Any]) -> dict[str, Any]:
    location = record.get("primary_location") or {}
    source = location.get("source") or {}
    authorships = record.get("authorships") or []
    authors = [(x.get("author") or {}).get("display_name") for x in authorships[:8]]
    return {
        "openalex_id": record.get("id"),
        "title": record.get("title") or "Untitled work",
        "publication_year": record.get("publication_year"),
        "publication_date": record.get("publication_date"),
        "doi": record.get("doi"),
        "work_type": record.get("type"),
        "cited_by_count": record.get("cited_by_count") or 0,
        "venue": source.get("display_name"),
        "landing_page_url": location.get("landing_page_url"),
        "authors": [name for name in authors if name],
    }


async def search_openalex_authors(search: str, per_page: int = 20, country_code: str | None = None, mailto: str | None = None) -> dict[str, Any]:
    params: dict[str, Any] = {"search": search, "per-page": per_page, "select": SELECT_FIELDS}
    if country_code:
        params["filter"] = f"last_known_institutions.country_code:{country_code.upper()}"
    if mailto:
        params["mailto"] = mailto
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0), headers={"User-Agent": "PhDCompass/0.2 (academic researcher discovery)"}) as client:
            response = await client.get(OPENALEX_AUTHORS_URL, params=params)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise OpenAlexError("OpenAlex is temporarily unavailable. Please try again.") from exc
    results = payload.get("results", [])
    if not isinstance(results, list):
        raise OpenAlexError("OpenAlex returned an unexpected response.")
    return {
        "source": "OpenAlex", "count": len(results), "total_count": (payload.get("meta") or {}).get("count"),
        "results": [normalize_author(item) for item in results],
        "notice": "Researcher discovery only. Recruitment status remains unknown until verified against an official source.",
    }


async def get_openalex_author_profile(author_id: str, works_limit: int = 10, mailto: str | None = None) -> dict[str, Any]:
    """Fetch one author and a bounded list of their most recent indexed works."""
    headers = {"User-Agent": "PhDCompass/0.2 (academic researcher discovery)"}
    common_params = {"mailto": mailto} if mailto else {}
    author_url = f"{OPENALEX_AUTHORS_URL}/{author_id}"
    works_params = {
        "filter": f"author.id:{author_id}", "sort": "publication_date:desc",
        "per-page": works_limit, "select": WORK_FIELDS, **common_params,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0), headers=headers) as client:
            author_response = await client.get(author_url, params=common_params)
            if author_response.status_code == 404:
                raise OpenAlexNotFound("Researcher not found in OpenAlex.")
            author_response.raise_for_status()
            author = author_response.json()
            works_response = await client.get(f"{OPENALEX_API}/works", params=works_params)
            works_response.raise_for_status()
            works_payload = works_response.json()
    except OpenAlexNotFound:
        raise
    except (httpx.HTTPError, ValueError) as exc:
        raise OpenAlexError("OpenAlex is temporarily unavailable. Please try again.") from exc
    works = works_payload.get("results", [])
    if not isinstance(works, list):
        raise OpenAlexError("OpenAlex returned an unexpected works response.")
    return {
        "researcher": normalize_author(author),
        "recent_works": [normalize_work(work) for work in works],
        "works_count_returned": len(works),
        "source": "OpenAlex",
        "notice": "Recent indexed works are research signals, not evidence that this researcher is accepting PhD students.",
    }
