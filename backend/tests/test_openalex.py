from app.services.openalex import normalize_author

def test_normalize_author_preserves_institution_and_topics():
    author = normalize_author({
        "id": "https://openalex.org/A123",
        "display_name": "Ada Researcher",
        "orcid": "https://orcid.org/0000-0000-0000-0000",
        "works_count": 12,
        "cited_by_count": 345,
        "last_known_institutions": [{
            "id": "https://openalex.org/I1",
            "display_name": "Example University",
            "country_code": "GB",
            "ror": "https://ror.org/example",
            "type": "education"
        }],
        "topics": [{"id": "https://openalex.org/T1", "display_name": "Natural language processing", "score": 0.91}]
    })
    assert author["full_name"] == "Ada Researcher"
    assert author["country_code"] == "GB"
    assert author["institutions"][0]["name"] == "Example University"
    assert author["research_topics"][0]["name"] == "Natural language processing"
    assert author["recruitment_status"] == "unknown"

def test_missing_openalex_fields_are_safe():
    author = normalize_author({"display_name": "New Scholar"})
    assert author["works_count"] == 0
    assert author["institutions"] == []
    assert author["country_code"] is None
    assert author["recruitment_status"] == "unknown"
