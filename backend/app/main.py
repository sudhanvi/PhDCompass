from contextlib import asynccontextmanager
from datetime import datetime, timezone
import logging

from fastapi import FastAPI, Depends, HTTPException, Query, Path
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, or_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import Base, get_db, get_engine, DatabaseConfigurationError
from app.config import settings
from app.models import Professor, Researcher, Opportunity, Evidence, RecruitmentStatus
from app.schemas import ProfessorOut, OpportunityOut, EvidenceOut
from app.discovery_schemas import OpenAlexSearchResponse, OpenAlexAuthorProfile
from app.services.openalex import search_openalex_authors, get_openalex_author_profile, OpenAlexError, OpenAlexNotFound

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Do not let a missing or malformed DATABASE_URL prevent the API from starting.
    # Database-backed endpoints return a clear 503 until configuration is corrected.
    try:
        Base.metadata.create_all(bind=get_engine())
    except Exception:
        logger.exception("Database initialization failed; starting API in degraded mode.")
    yield


app = FastAPI(title="PhDCompass API", description="Global, evidence-first discovery of academic supervisors and research opportunities.", version="0.4.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    try:
        with get_engine().connect():
            pass
    except DatabaseConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        logger.exception("Database health check failed.")
        raise HTTPException(
            status_code=503,
            detail="The API is running, but the database connection failed. Check DATABASE_URL and Neon availability.",
        ) from exc
    return {"status": "ok", "service": "phdcompass-api", "version": app.version, "database": "connected"}


def _persist_researchers(db: Session, authors: list[dict]):
    """Upsert OpenAlex authors by their stable OpenAlex ID."""
    now = datetime.now(timezone.utc)
    saved = 0
    for author in authors:
        openalex_id = author.get("openalex_id")
        if not openalex_id:
            continue
        record = db.scalar(select(Researcher).where(Researcher.openalex_id == openalex_id))
        if record is None:
            record = Researcher(openalex_id=openalex_id, full_name=author.get("full_name") or "Unknown author")
            db.add(record)
            saved += 1
        record.full_name = author.get("full_name") or "Unknown author"
        record.orcid = author.get("orcid")
        record.country_code = author.get("country_code")
        record.institutions = author.get("institutions") or []
        record.research_topics = author.get("research_topics") or []
        record.works_count = author.get("works_count") or 0
        record.cited_by_count = author.get("cited_by_count") or 0
        record.profile_url = author.get("profile_url") or openalex_id
        record.source = "OpenAlex"
        # Discovery data must never imply that a researcher is recruiting.
        record.recruitment_status = RecruitmentStatus.unknown
        record.last_seen_at = now
    db.commit()
    return saved


def _researcher_out(record: Researcher):
    institutions = record.institutions or []
    topics = record.research_topics or []
    return {
        "id": record.id,
        "openalex_id": record.openalex_id,
        "full_name": record.full_name,
        "title": None,
        "department": " · ".join(x.get("name") for x in institutions if x.get("name")) or None,
        "country": record.country_code or "Unknown",
        "profile_url": record.profile_url,
        "research_areas": ", ".join(x.get("name") for x in topics if x.get("name")),
        "recruitment_status": record.recruitment_status.value,
        "funding_type": "unknown",
        "last_verified_at": None,
        "orcid": record.orcid,
        "works_count": record.works_count,
        "cited_by_count": record.cited_by_count,
        "institutions": institutions,
        "research_topics": topics,
        "source": record.source,
    }


@app.get("/api/v1/discovery/openalex/authors", response_model=OpenAlexSearchResponse)
async def discover_openalex_authors(
    search: str = Query(min_length=2, max_length=120, description="Research topic, scholar name, or institution"),
    per_page: int = Query(default=20, ge=1, le=25),
    country_code: str | None = Query(default=None, min_length=2, max_length=2, pattern="^[A-Za-z]{2}$"),
    db: Session = Depends(get_db),
):
    """Discover and persist scholarly author profiles; recruitment remains unverified."""
    try:
        result = await search_openalex_authors(search=search.strip(), per_page=per_page, country_code=country_code, mailto=settings.openalex_mailto)
        _persist_researchers(db, result["results"])
        return result
    except OpenAlexError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/v1/researchers")
def list_researchers(
    q: str | None = None,
    country: str | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Search persisted OpenAlex researchers, not just the live API response."""
    stmt = select(Researcher)
    if q:
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Researcher.full_name.ilike(term), Researcher.openalex_id.ilike(term)))
    if country:
        stmt = stmt.where(Researcher.country_code.ilike(country.strip()))
    records = db.scalars(stmt.order_by(Researcher.cited_by_count.desc(), Researcher.full_name).offset(offset).limit(limit))
    return [_researcher_out(record) for record in records]


@app.get("/api/v1/researchers/count")
def researcher_count(db: Session = Depends(get_db)):
    return {"count": db.query(Researcher).count(), "source": "OpenAlex", "recruitment_status": "unknown_by_default"}


@app.get("/api/v1/discovery/openalex/authors/{author_id}", response_model=OpenAlexAuthorProfile)
async def openalex_author_profile(
    author_id: str = Path(pattern="^A[0-9]+$", description="OpenAlex author ID, e.g. A1234567890"),
    works_limit: int = Query(default=10, ge=1, le=25),
):
    """Return an OpenAlex author profile and a bounded list of recent indexed works."""
    try:
        return await get_openalex_author_profile(author_id=author_id, works_limit=works_limit, mailto=settings.openalex_mailto)
    except OpenAlexNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except OpenAlexError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/v1/professors", response_model=list[ProfessorOut])
def list_professors(q: str | None = None, country: str | None = None, research_area: str | None = None, status: RecruitmentStatus | None = None, limit: int = Query(default=25, ge=1, le=100), offset: int = Query(default=0, ge=0), db: Session = Depends(get_db)):
    stmt = select(Professor)
    if q:
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Professor.full_name.ilike(term), Professor.department.ilike(term)))
    if country:
        stmt = stmt.where(Professor.country.ilike(country.strip()))
    if research_area:
        stmt = stmt.where(Professor.research_areas.ilike(f"%{research_area.strip()}%"))
    if status:
        stmt = stmt.where(Professor.recruitment_status == status)
    return list(db.scalars(stmt.order_by(Professor.full_name).offset(offset).limit(limit)).unique())


@app.get("/api/v1/professors/{professor_id}", response_model=ProfessorOut)
def get_professor(professor_id: int, db: Session = Depends(get_db)):
    person = db.get(Professor, professor_id)
    if not person:
        raise HTTPException(status_code=404, detail="Professor not found")
    return person


@app.get("/api/v1/professors/{professor_id}/evidence", response_model=list[EvidenceOut])
def professor_evidence(professor_id: int, db: Session = Depends(get_db)):
    if not db.get(Professor, professor_id):
        raise HTTPException(status_code=404, detail="Professor not found")
    stmt = select(Evidence).where(Evidence.professor_id == professor_id).order_by(Evidence.observed_at.desc())
    return list(db.scalars(stmt))


@app.get("/api/v1/opportunities")
def list_opportunities(q: str | None = None, country: str | None = None, funding: str | None = None, limit: int = Query(default=25, ge=1, le=100), offset: int = Query(default=0, ge=0), db: Session = Depends(get_db)):
    stmt = select(Opportunity).where(Opportunity.status == "open")
    if q:
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Opportunity.title.ilike(term), Opportunity.description.ilike(term)))
    if country:
        stmt = stmt.where(Opportunity.country.ilike(country.strip()))
    if funding:
        stmt = stmt.where(Opportunity.funding_type == funding)
    return list(db.scalars(stmt.order_by(Opportunity.deadline).offset(offset).limit(limit)))
