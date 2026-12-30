from pydantic import BaseModel, Field


class ResearchTopic(BaseModel):
    openalex_id: str | None = None
    name: str | None = None
    score: float | None = None


class ResearchInstitution(BaseModel):
    openalex_id: str | None = None
    name: str | None = None
    country_code: str | None = None
    ror: str | None = None
    type: str | None = None


class OpenAlexAuthor(BaseModel):
    openalex_id: str | None = None
    full_name: str
    orcid: str | None = None
    works_count: int = 0
    cited_by_count: int = 0
    country_code: str | None = None
    institutions: list[ResearchInstitution] = Field(default_factory=list)
    research_topics: list[ResearchTopic] = Field(default_factory=list)
    profile_url: str | None = None
    source: str = "OpenAlex"
    recruitment_status: str = "unknown"
    recruitment_note: str


class OpenAlexSearchResponse(BaseModel):
    source: str
    count: int
    total_count: int | None = None
    results: list[OpenAlexAuthor]
    notice: str


class OpenAlexWork(BaseModel):
    openalex_id: str | None = None
    title: str
    publication_year: int | None = None
    publication_date: str | None = None
    doi: str | None = None
    work_type: str | None = None
    cited_by_count: int = 0
    venue: str | None = None
    landing_page_url: str | None = None
    authors: list[str] = Field(default_factory=list)


class OpenAlexAuthorProfile(BaseModel):
    researcher: OpenAlexAuthor
    recent_works: list[OpenAlexWork]
    works_count_returned: int
    source: str
    notice: str
