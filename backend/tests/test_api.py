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

def test_openalex_discovery_endpoint_persists_researcher(monkeypatch):
    async def fake_search_openalex_authors(search, per_page, country_code, mailto):
        return {
            "source": "OpenAlex", "count": 1, "total_count": 1,
            "results": [{
                "openalex_id": "https://openalex.org/A123",
                "full_name": "Test Scholar", "orcid": None,
                "works_count": 8, "cited_by_count": 30, "country_code": "GB",
                "institutions": [{"name": "Test University", "country_code": "GB"}],
                "research_topics": [{"name": "Machine learning"}],
                "profile_url": "https://openalex.org/A123", "source": "OpenAlex",
                "recruitment_status": "unknown",
                "recruitment_note": "OpenAlex does not provide verified PhD recruitment status."
            }],
            "notice": "Researcher discovery only."
        }
    monkeypatch.setattr("app.main.search_openalex_authors", fake_search_openalex_authors)
    with TestClient(app) as client:
        response = client.get("/api/v1/discovery/openalex/authors?search=machine%20learning&country_code=GB")
        assert response.status_code == 200
        assert response.json()["results"][0]["full_name"] == "Test Scholar"
        saved = client.get("/api/v1/researchers?q=Test%20Scholar")
        assert saved.status_code == 200
        assert saved.json()[0]["openalex_id"] == "https://openalex.org/A123"
        assert saved.json()[0]["recruitment_status"] == "unknown"
        assert saved.json()[0]["works_count"] == 8

def test_researcher_count_endpoint():
    with TestClient(app) as client:
        response = client.get("/api/v1/researchers/count")
        assert response.status_code == 200
        assert "count" in response.json()

def test_openalex_requires_search_term():
    with TestClient(app) as client:
        response = client.get("/api/v1/discovery/openalex/authors?search=x")
        assert response.status_code == 422
