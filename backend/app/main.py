from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query, Path
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from app.database import Base, engine, get_db
from app.config import settings
from app.models import Professor, Opportunity, Evidence, RecruitmentStatus
from app.schemas import ProfessorOut, OpportunityOut, EvidenceOut
from app.discovery_schemas import OpenAlexSearchResponse, OpenAlexAuthorProfile
from app.services.openalex import search_openalex_authors, get_openalex_author_profile, OpenAlexError, OpenAlexNotFound

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title="PhDCompass API", description="Global, evidence-first discovery of academic supervisors and research opportunities.", version="0.3.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/health")
def health():
    return {"status": "ok", "service": "phdcompass-api", "version": app.version}

@app.get("/api/v1/discovery/openalex/authors", response_model=OpenAlexSearchResponse)
async def discover_openalex_authors(
    search: str = Query(min_length=2, max_length=120, description="Research topic, scholar name, or institution"),
    per_page: int = Query(default=20, ge=1, le=25),
    country_code: str | None = Query(default=None, min_length=2, max_length=2, pattern="^[A-Za-z]{2}$"),
):
    """Discover scholarly author profiles; recruitment status is not asserted."""
    try:
        return await search_openalex_authors(search=search.strip(), per_page=per_page, country_code=country_code, mailto=settings.openalex_mailto)
    except OpenAlexError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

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

@app.get("/api/v1/opportunities", response_model=list[OpportunityOut])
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
