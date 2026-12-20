from typing import Literal
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.database import SessionLocal
from app.models import (
    Candidate,
    CandidateMatch,
    Job,
    LearningRoadmap,
    ResourceCache,
    RoadmapProgress,
)
from app.services.roadmap_service import compute_skill_gap, generate_roadmap_graph
from app.services.tutor_service import get_node_resources, teach_node

router = APIRouter(prefix="/api/v1/roadmap", tags=["Skill Gap & Roadmap"])


class GapRequest(BaseModel):
    candidate_id: int
    job_id: int


class GenerateRoadmapRequest(BaseModel):
    candidate_id: int
    job_id: int


class TeachRequest(BaseModel):
    roadmap_id: int
    node_id: str
    node_title: str


class ProgressUpdateRequest(BaseModel):
    node_id: str
    status: Literal["todo", "in_progress", "done"]
    quiz_score: float | None = None


@router.post("/gap-analysis")
def gap_analysis(req: GapRequest):
    db = SessionLocal()
    try:
        candidate = db.query(Candidate).filter(Candidate.id == req.candidate_id).first()
        job = db.query(Job).filter(Job.id == req.job_id).first()
        if not candidate or not job:
            raise HTTPException(status_code=404, detail="Candidate or Job not found")

        diff = compute_skill_gap(candidate.technical_skills or [], job.required_skills or [])
        total = max(len(job.required_skills or []), 1)
        readiness = round((len(diff["matched"]) / total) * 100, 2)
        return {
            "candidate_id": candidate.id,
            "job_id": job.id,
            "role": job.job_title,
            "readiness_percentage": readiness,
            "matched_skills": diff["matched"],
            "missing_skills": diff["missing"],
        }
    finally:
        db.close()


@router.post("/generate")
def create_roadmap(req: GenerateRoadmapRequest):
    db = SessionLocal()
    try:
        candidate = db.query(Candidate).filter(Candidate.id == req.candidate_id).first()
        job = db.query(Job).filter(Job.id == req.job_id).first()
        if not candidate or not job:
            raise HTTPException(status_code=404, detail="Candidate or Job not found")

        match = (
            db.query(CandidateMatch)
            .filter(
                CandidateMatch.candidate_id == req.candidate_id,
                CandidateMatch.job_id == req.job_id,
            )
            .order_by(CandidateMatch.id.desc())
            .first()
        )
        missing = (
            match.missing_skills
            if match and match.missing_skills
            else compute_skill_gap(candidate.technical_skills or [], job.required_skills or [])["missing"]
        )

        graph = generate_roadmap_graph(job.job_title, candidate.technical_skills or [], missing)
        roadmap = LearningRoadmap(
            job_id=job.id,
            candidate_id=candidate.id,
            role_title=job.job_title,
            graph_json=graph,
        )
        db.add(roadmap)
        db.commit()
        db.refresh(roadmap)

        return {"roadmap_id": roadmap.id, "graph": graph, "progress": {}}
    finally:
        db.close()


@router.get("/{roadmap_id}")
def get_roadmap(roadmap_id: int):
    db = SessionLocal()
    try:
        roadmap = db.query(LearningRoadmap).filter(LearningRoadmap.id == roadmap_id).first()
        if not roadmap:
            raise HTTPException(status_code=404, detail="Roadmap not found")

        rows = db.query(RoadmapProgress).filter(RoadmapProgress.roadmap_id == roadmap_id).all()
        progress = {r.node_id: {"status": r.status, "quiz_score": r.quiz_score} for r in rows}
        nodes = (roadmap.graph_json or {}).get("nodes", [])
        done_count = sum(1 for n in nodes if progress.get(n["id"], {}).get("status") == "done")
        pct = round((done_count / len(nodes)) * 100, 1) if nodes else 100.0

        return {
            "roadmap_id": roadmap.id,
            "role": roadmap.role_title,
            "completion_percentage": pct,
            "graph": roadmap.graph_json,
            "progress": progress,
        }
    finally:
        db.close()


@router.get("/resources")
def resources(node: str = Query(...), title: str = Query(...)):
    db = SessionLocal()
    try:
        key = f"res:{node.lower()}:{title.lower()}"
        cached = db.query(ResourceCache).filter(ResourceCache.cache_key == key).first()
        if cached:
            return cached.payload_json

        payload = get_node_resources(node, title)
        db.add(ResourceCache(cache_key=key, payload_json=payload))
        db.commit()
        return payload
    finally:
        db.close()


@router.post("/teach")
def teach(req: TeachRequest):
    db = SessionLocal()
    try:
        roadmap = db.query(LearningRoadmap).filter(LearningRoadmap.id == req.roadmap_id).first()
        if not roadmap:
            raise HTTPException(status_code=404, detail="Roadmap not found")
        candidate = db.query(Candidate).filter(Candidate.id == roadmap.candidate_id).first()

        key = f"teach:{roadmap.role_title.lower()}:{req.node_id.lower()}"
        cached = db.query(ResourceCache).filter(ResourceCache.cache_key == key).first()
        if cached:
            return cached.payload_json

        payload = teach_node(
            req.node_title,
            roadmap.role_title,
            candidate.technical_skills if candidate else [],
        )
        db.add(ResourceCache(cache_key=key, payload_json=payload))
        db.commit()
        return payload
    finally:
        db.close()


@router.patch("/{roadmap_id}/progress")
def update_progress(roadmap_id: int, req: ProgressUpdateRequest):
    db = SessionLocal()
    try:
        row = (
            db.query(RoadmapProgress)
            .filter(
                RoadmapProgress.roadmap_id == roadmap_id,
                RoadmapProgress.node_id == req.node_id,
            )
            .first()
        )
        if row:
            row.status = req.status
            if req.quiz_score is not None:
                row.quiz_score = req.quiz_score
        else:
            row = RoadmapProgress(
                roadmap_id=roadmap_id,
                node_id=req.node_id,
                status=req.status,
                quiz_score=req.quiz_score,
            )
            db.add(row)
        db.commit()
        return {"node_id": req.node_id, "status": req.status}
    finally:
        db.close()
