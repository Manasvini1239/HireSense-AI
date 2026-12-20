from io import BytesIO

from fastapi import (
    APIRouter, UploadFile, File, Form, HTTPException
)
from pypdf import PdfReader

from app.database import SessionLocal
from app.models import Candidate, Job, CandidateMatch

from app.services.resume_parser import parse_resume
from app.services.job_analyzer import analyze_job_description
from app.services.matching_engine import calculate_resume_match

from app.schemas.matching import MatchingResponse


router = APIRouter(
    prefix="/api/v1/matching",
    tags=["AI Resume Matching"]
)


def to_dict(value):
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if hasattr(value, "dict"):
        return value.dict()
    return dict(value)


def get_value(data, *keys, default=None):
    for key in keys:
        if key in data and data[key] is not None:
            return data[key]
    return default


# ==========================================
# MATCH RESUME AND SAVE RESULT
# ==========================================

@router.post(
    "/score",
    response_model=MatchingResponse
)
async def match_resume_to_job(
    file: UploadFile = File(...),
    job_title: str = Form(...),
    description: str = Form(...),
    required_skills: str = Form("")
):

    db = SessionLocal()

    try:
        # 1. Validate PDF
        if not file.filename or not file.filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail="Only PDF resumes are supported."
            )

        file_bytes = await file.read()

        if not file_bytes:
            raise HTTPException(
                status_code=400,
                detail="Uploaded PDF is empty."
            )

        # 2. Extract PDF text
        pdf_reader = PdfReader(BytesIO(file_bytes))

        extracted_text = "\n".join(
            page.extract_text() or ""
            for page in pdf_reader.pages
        )

        if not extracted_text.strip():
            raise HTTPException(
                status_code=400,
                detail="Could not extract text from PDF."
            )

        # 3. Parse candidate
        profile = to_dict(parse_resume(extracted_text))

        candidate_name = get_value(
            profile, "candidate_name", "name"
        )
        email = get_value(profile, "email")
        candidate_skills = get_value(
            profile, "technical_skills",
            "candidate_skills", default=[]
        ) or []

        # 4. Find existing candidate or create new candidate
        candidate = None

        if email:
            candidate = db.query(Candidate).filter(
                Candidate.email == email
            ).first()

        if candidate is None:
            candidate = Candidate(
                candidate_name=candidate_name,
                email=email,
                filename=file.filename,
                technical_skills=candidate_skills
            )
            db.add(candidate)
            db.flush()
        else:
            candidate.candidate_name = candidate_name or candidate.candidate_name
            candidate.filename = file.filename
            candidate.technical_skills = candidate_skills

        # 5. Analyze job description
        manual_skills = [
            skill.strip()
            for skill in required_skills.split(",")
            if skill.strip()
        ]

        job_analysis = analyze_job_description(
            job_title=job_title,
            description=description,
            manual_skills=manual_skills
        )

        job_data = to_dict(job_analysis)

        analyzed_skills = get_value(
            job_data, "required_skills", default=manual_skills
        ) or manual_skills

        # 6. Find existing job or create a new one
        job = db.query(Job).filter(
            Job.job_title == job_title,
            Job.description == description
        ).first()

        if job is None:
            job = Job(
                job_title=job_title,
                description=description,
                required_skills=analyzed_skills
            )
            db.add(job)
            db.flush()

        # 7. Calculate AI matching score
        result = to_dict(
            calculate_resume_match(profile, job_analysis)
        )

        match_percentage = float(
            get_value(result, "match_percentage", default=0)
        )

        matched_skills = get_value(
            result, "matched_skills", default=[]
        ) or []

        missing_skills = get_value(
            result, "missing_skills", default=[]
        ) or []

        # 8. Calculate candidate rank for this job
        higher_scores = db.query(CandidateMatch).filter(
            CandidateMatch.job_id == job.id,
            CandidateMatch.match_percentage > match_percentage
        ).count()

        candidate_rank = higher_scores + 1

        # 9. Save matching result
        saved_match = CandidateMatch(
            candidate_id=candidate.id,
            job_id=job.id,
            match_percentage=match_percentage,
            rank=candidate_rank,
            matched_skills=matched_skills,
            missing_skills=missing_skills
        )

        db.add(saved_match)
        db.commit()
        db.refresh(saved_match)

        # 10. Return complete result
        return {
            "job_title": job.job_title,
            "candidate_name": candidate.candidate_name,
            "email": candidate.email,
            "match_percentage": match_percentage,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "candidate_skills": candidate_skills,
            "required_skills": analyzed_skills,
            "total_required_skills": len(analyzed_skills),
            "total_matched_skills": len(matched_skills),
            "candidate_id": candidate.id,
            "job_id": job.id,
            "match_id": saved_match.id,
            "rank": candidate_rank,
            "database_status": "Saved successfully"
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Resume matching failed: {str(e)}"
        )

    finally:
        db.close()
        await file.close()


# ==========================================
# GET ALL SAVED MATCHES
# ==========================================

@router.get("/results")
async def get_all_matches():

    db = SessionLocal()

    try:
        matches = db.query(CandidateMatch).order_by(
            CandidateMatch.match_percentage.desc()
        ).all()

        return {
            "total_matches": len(matches),
            "matches": [
                {
                    "match_id": m.id,
                    "candidate_id": m.candidate_id,
                    "job_id": m.job_id,
                    "match_percentage": m.match_percentage,
                    "rank": m.rank,
                    "matched_skills": m.matched_skills,
                    "missing_skills": m.missing_skills,
                    "created_at": (
                        m.created_at.isoformat()
                        if m.created_at else None
                    )
                }
                for m in matches
            ]
        }

    finally:
        db.close()


# ==========================================
# GET MATCH BY ID
# ==========================================

@router.get("/results/{match_id}")
async def get_match_by_id(match_id: int):

    db = SessionLocal()

    try:
        match = db.query(CandidateMatch).filter(
            CandidateMatch.id == match_id
        ).first()

        if not match:
            raise HTTPException(
                status_code=404,
                detail="Matching result not found."
            )

        return {
            "match_id": match.id,
            "candidate_id": match.candidate_id,
            "job_id": match.job_id,
            "match_percentage": match.match_percentage,
            "rank": match.rank,
            "matched_skills": match.matched_skills,
            "missing_skills": match.missing_skills,
            "created_at": (
                match.created_at.isoformat()
                if match.created_at else None
            )
        }

    finally:
        db.close()
