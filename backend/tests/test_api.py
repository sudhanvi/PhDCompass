from fastapi.testclient import TestClient
from app.main import app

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
        return {
            "source": "OpenAlex",
            "count": 1,
            "total_count": 1,
            "results": [{
                "openalex_id": "https://openalex.org/A123",
                "full_name": "Test Scholar",
                "orcid": None,
                "works_count": 8,
                "cited_by_count": 30,
                "country_code": "GB",
                "institutions": [],
                "research_topics": [],
                "profile_url": "https://openalex.org/A123",
                "source": "OpenAlex",
                "recruitment_status": "unknown",
                "recruitment_note": "OpenAlex does not provide verified PhD recruitment status."
            }],
            "notice": "Researcher discovery only."
        }
    monkeypatch.setattr("app.main.search_openalex_authors", fake_search_openalex_authors)
    with TestClient(app) as client:
        response = client.get("/api/v1/discovery/openalex/authors?search=machine%20learning&country_code=GB")
        assert response.status_code == 200
        body = response.json()
        assert body["results"][0]["full_name"] == "Test Scholar"
        assert body["results"][0]["recruitment_status"] == "unknown"

def test_openalex_requires_search_term():
    with TestClient(app) as client:
        response = client.get("/api/v1/discovery/openalex/authors?search=x")
        assert response.status_code == 422
