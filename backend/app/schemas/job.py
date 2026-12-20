
from pydantic import BaseModel, Field
from typing import List


class JobDescriptionRequest(BaseModel):
    job_title: str = Field(
        ...,
        min_length=2,
        max_length=150
    )

    description: str = Field(
        ...,
        min_length=20
    )

    required_skills: List[str] = Field(
        default_factory=list
    )


class JobAnalysisResponse(BaseModel):
    job_title: str
    required_skills: List[str]
    detected_skills: List[str]
    missing_from_description: List[str]
    experience_required: str
    total_required_skills: int

    job_id: int
    database_status: str
