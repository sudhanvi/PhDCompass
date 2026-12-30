import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.openalex import normalize_author, normalize_work, get_openalex_author_profile


def test_normalize_author_preserves_institution_and_topics():
    author = normalize_author({"id":"https://openalex.org/A123","display_name":"Ada Researcher","works_count":12,"cited_by_count":345,"last_known_institutions":[{"id":"https://openalex.org/I1","display_name":"Example University","country_code":"GB"}],"topics":[{"id":"https://openalex.org/T1","display_name":"Natural language processing","score":0.91}]})
    assert author["full_name"] == "Ada Researcher"
    assert author["country_code"] == "GB"
    assert author["institutions"][0]["name"] == "Example University"
    assert author["research_topics"][0]["name"] == "Natural language processing"
    assert author["recruitment_status"] == "unknown"


def test_missing_openalex_fields_are_safe():
    author = normalize_author({"display_name":"New Scholar"})
    assert author["works_count"] == 0
    assert author["institutions"] == []
    assert author["country_code"] is None
    assert author["recruitment_status"] == "unknown"


def test_normalize_work_extracts_publication_metadata():
    work = normalize_work({"id":"https://openalex.org/W1","title":"Code-mixed language identification","publication_year":2025,"publication_date":"2025-04-01","doi":"https://doi.org/10.1234/example","type":"article","cited_by_count":7,"primary_location":{"landing_page_url":"https://example.org/paper","source":{"display_name":"Journal of NLP"}},"authorships":[{"author":{"display_name":"Ada Researcher"}}]})
    assert work["title"] == "Code-mixed language identification"
    assert work["venue"] == "Journal of NLP"
    assert work["authors"] == ["Ada Researcher"]


@pytest.mark.anyio
async def test_author_profile_fetches_author_and_recent_works(monkeypatch):
    calls = []
    class FakeResponse:
        status_code = 200
        def __init__(self, payload): self.payload = payload
        def raise_for_status(self): return None
        def json(self): return self.payload
    class FakeClient:
        def __init__(self, *args, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return None
        async def get(self, url, params=None):
            calls.append((url, params))
            if url.endswith("/authors/A123"):
                return FakeResponse({"id":"https://openalex.org/A123","display_name":"Ada Researcher"})
            return FakeResponse({"results":[{"id":"https://openalex.org/W1","title":"Recent work","publication_year":2026,"publication_date":"2026-05-01","authorships":[]}]})
    monkeypatch.setattr("app.services.openalex.httpx.AsyncClient", FakeClient)
    profile = await get_openalex_author_profile("A123", works_limit=5)
    assert profile["researcher"]["full_name"] == "Ada Researcher"
    assert profile["recent_works"][0]["title"] == "Recent work"
    assert profile["works_count_returned"] == 1
    assert calls[1][1]["per-page"] == 5
    assert calls[1][1]["filter"] == "author.id:A123"


def test_health():
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


def test_professor_endpoint_empty_by_default():
    with TestClient(app) as client:
        response = client.get("/api/v1/professors")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


def test_openalex_discovery_endpoint(monkeypatch):
    async def fake_search_openalex_authors(search, per_page, country_code, mailto):
        return {"source":"OpenAlex","count":1,"total_count":1,"results":[{"openalex_id":"https://openalex.org/A123","full_name":"Test Scholar","recruitment_status":"unknown","recruitment_note":"OpenAlex does not provide verified PhD recruitment status."}],"notice":"Researcher discovery only."}
    monkeypatch.setattr("app.main.search_openalex_authors", fake_search_openalex_authors)
    with TestClient(app) as client:
        response = client.get("/api/v1/discovery/openalex/authors?search=machine%20learning&country_code=GB")
        assert response.status_code == 200
        assert response.json()["results"][0]["full_name"] == "Test Scholar"
        assert response.json()["results"][0]["recruitment_status"] == "unknown"


def test_openalex_author_profile_endpoint(monkeypatch):
    async def fake_profile(author_id, works_limit, mailto):
        return {"researcher":{"openalex_id":f"https://openalex.org/{author_id}","full_name":"Ada Researcher","recruitment_status":"unknown","recruitment_note":"OpenAlex does not provide verified PhD recruitment status."},"recent_works":[{"title":"Recent work","authors":[],"cited_by_count":0}],"works_count_returned":1,"source":"OpenAlex","notice":"Research signals only."}
    monkeypatch.setattr("app.main.get_openalex_author_profile", fake_profile)
    with TestClient(app) as client:
        response = client.get("/api/v1/discovery/openalex/authors/A123")
        assert response.status_code == 200
        assert response.json()["researcher"]["full_name"] == "Ada Researcher"
        assert response.json()["recent_works"][0]["title"] == "Recent work"


def test_openalex_author_id_validation():
    with TestClient(app) as client:
        response = client.get("/api/v1/discovery/openalex/authors/not-an-id")
        assert response.status_code == 422


def test_openalex_requires_search_term():
    with TestClient(app) as client:
        response = client.get("/api/v1/discovery/openalex/authors?search=x")
        assert response.status_code == 422
