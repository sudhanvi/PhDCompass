from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from app.database import Base, engine, get_db
from app.config import settings
from app.models import Professor, Opportunity, Evidence, RecruitmentStatus
from app.schemas import ProfessorOut, OpportunityOut, EvidenceOut

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(
    title="PhDCompass API",
    description="Global, evidence-first discovery of academic supervisors and research opportunities.",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok", "service": "phdcompass-api"}

@app.get("/api/v1/professors", response_model=list[ProfessorOut])
def list_professors(
    q: str | None = None,
    country: str | None = None,
    research_area: str | None = None,
    status: RecruitmentStatus | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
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
def list_opportunities(
    q: str | None = None,
    country: str | None = None,
    funding: str | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Opportunity).where(Opportunity.status == "open")
    if q:
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Opportunity.title.ilike(term), Opportunity.description.ilike(term)))
    if country:
        stmt = stmt.where(Opportunity.country.ilike(country.strip()))
    if funding:
        stmt = stmt.where(Opportunity.funding_type == funding)
    return list(db.scalars(stmt.order_by(Opportunity.deadline).offset(offset).limit(limit)))
