
from pydantic import BaseModel
from typing import List, Optional


class MatchingResponse(BaseModel):
    job_title: str

    candidate_name: Optional[str] = None
    email: Optional[str] = None

    match_percentage: float

    matched_skills: List[str]
    missing_skills: List[str]
    candidate_skills: List[str]
    required_skills: List[str]

    total_required_skills: int
    total_matched_skills: int

    candidate_id: int
    job_id: int
    match_id: int
    rank: int

    database_status: str
