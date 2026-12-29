from datetime import date, datetime
from pydantic import BaseModel, ConfigDict
from app.models import RecruitmentStatus, FundingType, Confidence

class ProfessorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    title: str | None
    department: str | None
    country: str
    profile_url: str | None
    research_areas: str
    recruitment_status: RecruitmentStatus
    funding_type: FundingType
    last_verified_at: datetime | None

class EvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    source_url: str
    source_title: str
    claim: str
    confidence: Confidence
    observed_at: datetime
    valid_until: date | None

class OpportunityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    institution_name: str
    country: str
    opportunity_type: str
    funding_type: FundingType
    application_url: str
    deadline: date | None
    status: str
