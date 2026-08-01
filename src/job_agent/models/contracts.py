"""Typed contracts shared across the agent and skills."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class SkillContractVersion(str, Enum):
    """Versioning for skill contracts."""

    V1 = "v1"


class JobCategory(str, Enum):
    """Normalized categories used for triage and recommendation."""

    SOFTWARE_ENGINEERING = "software_engineering"
    DATA_AI = "data_ai"
    PRODUCT = "product"
    DESIGN = "design"
    SALES_MARKETING = "sales_marketing"
    FINANCE = "finance"
    OPERATIONS = "operations"
    HUMAN_RESOURCES = "human_resources"
    CUSTOMER_SUPPORT = "customer_support"
    OTHER = "other"


class SeniorityLevel(str, Enum):
    """Normalized seniority labels."""

    INTERN = "intern"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    MANAGER = "manager"
    UNKNOWN = "unknown"


class ResumeTriageInput(BaseModel):
    """Input contract for resume triage skill."""

    contract_version: SkillContractVersion = SkillContractVersion.V1
    resume_text: str = Field(min_length=1)
    target_location: str = "Singapore"


class CandidateProfile(BaseModel):
    """Structured output from resume triage."""

    contract_version: SkillContractVersion = SkillContractVersion.V1
    candidate_name: str | None = None
    inferred_seniority: SeniorityLevel = SeniorityLevel.UNKNOWN
    inferred_categories: list[JobCategory] = Field(default_factory=list)
    extracted_skills: list[str] = Field(default_factory=list)
    preferred_job_keywords: list[str] = Field(default_factory=list)
    location_preference: str = "Singapore"
    years_of_experience: float | None = Field(default=None, ge=0)


class JobSearchInput(BaseModel):
    """Input contract for job search skill."""

    contract_version: SkillContractVersion = SkillContractVersion.V1
    target_location: str = "Singapore"
    keywords: list[str] = Field(default_factory=list)
    max_results: int = Field(default=40, ge=1, le=200)
    include_remote: bool = True


class SourceFetchResult(BaseModel):
    """Source-level telemetry information."""

    source_name: str
    fetched_at: datetime
    status: Literal["ok", "error"]
    error_message: str | None = None
    returned_count: int = 0


class RawJobPosting(BaseModel):
    """Raw posting as returned by source adapters."""

    source_name: str
    fetched_at: datetime
    title: str
    company: str
    location: str
    url: HttpUrl
    posted_at: datetime | None = None
    description: str = ""
    tags: list[str] = Field(default_factory=list)
    is_remote: bool = False


class NormalizedJobPosting(BaseModel):
    """Normalized posting with category and derived metadata."""

    source_name: str
    fetched_at: datetime
    title: str
    company: str
    location: str
    url: HttpUrl
    posted_at: datetime | None = None
    description: str = ""
    tags: list[str] = Field(default_factory=list)
    is_remote: bool = False
    category: JobCategory = JobCategory.OTHER
    seniority: SeniorityLevel = SeniorityLevel.UNKNOWN


class JobSearchOutput(BaseModel):
    """Output contract for job search skill."""

    contract_version: SkillContractVersion = SkillContractVersion.V1
    jobs: list[NormalizedJobPosting] = Field(default_factory=list)
    source_results: list[SourceFetchResult] = Field(default_factory=list)


class JobMatchScore(BaseModel):
    """Score breakdown used for explainability."""

    skills_match: float = Field(ge=0, le=1)
    category_match: float = Field(ge=0, le=1)
    seniority_match: float = Field(ge=0, le=1)
    location_match: float = Field(ge=0, le=1)
    recency_score: float = Field(ge=0, le=1)
    total_score: float = Field(ge=0, le=1)


class RankedJobRecommendation(BaseModel):
    """Single ranked recommendation."""

    rank: int = Field(ge=1)
    title: str
    company: str
    category: JobCategory
    location: str
    url: HttpUrl
    posted_at: datetime | None = None
    source_name: str
    score: JobMatchScore
    rationale: str


class JobMatchInput(BaseModel):
    """Input contract for ranking skill."""

    contract_version: SkillContractVersion = SkillContractVersion.V1
    candidate_profile: CandidateProfile
    jobs: list[NormalizedJobPosting]
    top_n: int = Field(default=10, ge=1, le=50)


class JobMatchOutput(BaseModel):
    """Output contract for ranking skill."""

    contract_version: SkillContractVersion = SkillContractVersion.V1
    recommendations: list[RankedJobRecommendation] = Field(default_factory=list)


class OrchestratorInput(BaseModel):
    """Input payload for the single orchestrator agent."""

    resume_path: str
    target_location: str = "Singapore"
    max_results: int = Field(default=40, ge=1, le=200)
    top_n: int = Field(default=10, ge=1, le=50)
    include_remote: bool = True
    output_json_path: str | None = None


class OrchestratorOutput(BaseModel):
    """Complete output payload from orchestrator."""

    candidate_profile: CandidateProfile
    search_output: JobSearchOutput
    match_output: JobMatchOutput
