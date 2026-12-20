
from io import BytesIO
from typing import Annotated

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException
)

from pypdf import PdfReader

from app.services.resume_parser import parse_resume
from app.services.job_analyzer import analyze_job_description
from app.services.ranking_engine import rank_candidates


router = APIRouter(
    prefix="/api/v1/ranking",
    tags=["AI Candidate Ranking"]
)


@router.post("/rank")
async def rank_uploaded_candidates(
    files: Annotated[
        list[UploadFile],
        File(description="Upload multiple PDF resumes")
    ],
    job_title: Annotated[str, Form()],
    description: Annotated[str, Form()],
    required_skills: Annotated[str, Form()] = ""
):

    profiles = []

    try:
        # Check uploaded resumes
        if not files:
            raise HTTPException(
                status_code=400,
                detail="Upload at least one resume."
            )

        # Process each uploaded resume
        for file in files:

            if not file.filename or not file.filename.lower().endswith(".pdf"):
                raise HTTPException(
                    status_code=400,
                    detail=f"{file.filename} is not a PDF file."
                )

            contents = await file.read()

            if not contents:
                raise HTTPException(
                    status_code=400,
                    detail=f"{file.filename} is empty."
                )

            # Extract text from PDF
            pdf_reader = PdfReader(BytesIO(contents))

            extracted_text = ""

            for page in pdf_reader.pages:
                extracted_text += page.extract_text() or ""

            if not extracted_text.strip():
                raise HTTPException(
                    status_code=400,
                    detail=f"No readable text found in {file.filename}."
                )

            # Parse candidate resume
            candidate_profile = parse_resume(extracted_text)

            candidate_profile["filename"] = file.filename

            profiles.append(candidate_profile)

        # Convert comma-separated skills into a list
        skills_list = [
            skill.strip()
            for skill in required_skills.split(",")
            if skill.strip()
        ]

        # Analyze job description
        job_analysis = analyze_job_description(
            job_title,
            description,
            manual_skills=skills_list
        )

        # Ensure required skills are a list
        if isinstance(job_analysis.get("required_skills"), str):
            job_analysis["required_skills"] = [
                skill.strip()
                for skill in job_analysis["required_skills"].split(",")
                if skill.strip()
            ]

        # Rank all candidates
        result = rank_candidates(
            profiles,
            job_analysis
        )

        return {
            "message": "Candidates ranked successfully.",
            **result
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Candidate ranking failed: {str(e)}"
        )
