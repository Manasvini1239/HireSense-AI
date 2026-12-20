from pathlib import Path
import shutil
import uuid

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from pypdf import PdfReader

from app.database import engine, Base, SessionLocal
from app import models
from app.models import Candidate

from app.api.ranking import router as ranking_router
from app.api.matching import router as matching_router
from app.api.jobs import router as jobs_router
from app.api.roadmap import router as roadmap_router

from app.services.resume_parser import parse_resume


# ==========================================
# CREATE APPLICATION
# ==========================================

app = FastAPI(
    title="HireSense AI",
    description="AI-Powered Recruitment and Talent Intelligence Platform",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

@app.on_event("startup")
def initialize_database():
    Base.metadata.create_all(bind=engine)
    print("HireSense AI database initialized successfully!")


# ==========================================
# REGISTER API ROUTERS
# ==========================================

app.include_router(jobs_router)
app.include_router(matching_router)
app.include_router(ranking_router)
app.include_router(roadmap_router)


# ==========================================
# UPLOAD DIRECTORY
# ==========================================

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


# ==========================================
# HOME API
# ==========================================

@app.get("/")
def home():
    return {
        "message": "Welcome to HireSense AI",
        "status": "running"
    }


# ==========================================
# HEALTH CHECK API
# ==========================================

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# ==========================================
# PROJECT INFORMATION API
# ==========================================

@app.get("/api/v1/info")
def project_info():
    return {
        "project": "HireSense AI",
        "version": "1.0.0",
        "description": "AI-Powered Recruitment and Talent Intelligence Platform"
    }


# ==========================================
# RESUME UPLOAD AND DATABASE STORAGE
# ==========================================

@app.post("/api/v1/resume/upload")
async def upload_resume(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    unique_filename = f"{uuid.uuid4()}_{Path(file.filename).name}"
    file_path = UPLOAD_DIR / unique_filename

    db = SessionLocal()

    try:
        # 1. Save uploaded PDF
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # 2. Extract PDF text
        pdf_reader = PdfReader(str(file_path))

        extracted_text = "\n".join(
            page.extract_text() or ""
            for page in pdf_reader.pages
        )

        if not extracted_text.strip():
            raise HTTPException(
                status_code=400,
                detail="Could not extract text from this PDF."
            )

        # 3. Parse candidate profile
        candidate_profile = parse_resume(extracted_text)

        # 4. Save candidate into SQLite
        candidate = Candidate(
            candidate_name=candidate_profile.get("candidate_name"),
            email=candidate_profile.get("email"),
            filename=unique_filename,
            technical_skills=candidate_profile.get("technical_skills") or []
        )

        db.add(candidate)
        db.commit()
        db.refresh(candidate)

        # 5. Return saved candidate information
        return {
            "message": "Resume uploaded and saved successfully!",
            "candidate_id": candidate.id,
            "filename": file.filename,
            "pages": len(pdf_reader.pages),
            "candidate_profile": candidate_profile,
            "database_status": "Saved successfully"
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Resume processing failed: {str(e)}"
        )

    finally:
        db.close()
        await file.close()


# ==========================================
# CUSTOM SWAGGER OPENAPI CONFIGURATION
# ==========================================

def custom_openapi():

    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    schema_name = (
        "Body_rank_uploaded_candidates_api_v1_ranking_rank_post"
    )

    if schema_name in openapi_schema["components"]["schemas"]:

        files_schema = (
            openapi_schema["components"]["schemas"]
            [schema_name]["properties"]["files"]
        )

        files_schema["items"] = {
            "type": "string",
            "format": "binary"
        }

    app.openapi_schema = openapi_schema

    return app.openapi_schema


app.openapi = custom_openapi
