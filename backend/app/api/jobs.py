
from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Job

from app.schemas.job import (
    JobDescriptionRequest,
    JobAnalysisResponse
)

from app.services.job_analyzer import analyze_job_description


router = APIRouter(
    prefix="/api/v1/jobs",
    tags=["Job Description Analysis"]
)


# ==========================================
# ANALYZE AND SAVE JOB DESCRIPTION
# ==========================================

@router.post(
    "/analyze",
    response_model=JobAnalysisResponse
)
async def analyze_job(request: JobDescriptionRequest):

    db = SessionLocal()

    try:
        # 1. Analyze job description
        result = analyze_job_description(
            job_title=request.job_title,
            description=request.description,
            manual_skills=request.required_skills
        )

        # 2. Convert result into dictionary
        if hasattr(result, "model_dump"):
            result = result.model_dump()
        elif not isinstance(result, dict):
            result = dict(result)

        # 3. Save job into SQLite
        new_job = Job(
            job_title=request.job_title,
            description=request.description,
            required_skills=result.get(
                "required_skills",
                request.required_skills
            )
        )

        db.add(new_job)
        db.commit()
        db.refresh(new_job)

        # 4. Return analysis and database ID
        result["job_id"] = new_job.id
        result["database_status"] = "Saved successfully"

        return result

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Job analysis or database saving failed: {str(e)}"
        )

    finally:
        db.close()


# ==========================================
# GET ALL SAVED JOBS
# ==========================================

@router.get("/")
async def get_all_jobs():

    db = SessionLocal()

    try:
        jobs = db.query(Job).order_by(
            Job.id.desc()
        ).all()

        return {
            "total_jobs": len(jobs),
            "jobs": [
                {
                    "job_id": job.id,
                    "job_title": job.job_title,
                    "description": job.description,
                    "required_skills": job.required_skills,
                    "created_at": (
                        job.created_at.isoformat()
                        if job.created_at else None
                    )
                }
                for job in jobs
            ]
        }

    finally:
        db.close()


# ==========================================
# GET JOB BY ID
# ==========================================

@router.get("/{job_id}")
async def get_job(job_id: int):

    db = SessionLocal()

    try:
        job = db.query(Job).filter(
            Job.id == job_id
        ).first()

        if not job:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )

        return {
            "job_id": job.id,
            "job_title": job.job_title,
            "description": job.description,
            "required_skills": job.required_skills,
            "created_at": (
                job.created_at.isoformat()
                if job.created_at else None
            )
        }

    finally:
        db.close()
