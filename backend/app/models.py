from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    ForeignKey,
    JSON
)

from app.database import Base


# ==========================================
# JOB TABLE
# ==========================================

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    required_skills = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)


# ==========================================
# CANDIDATE TABLE
# ==========================================

class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    candidate_name = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    filename = Column(String(255), nullable=True)
    technical_skills = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)


# ==========================================
# CANDIDATE MATCH TABLE
# ==========================================

class CandidateMatch(Base):
    __tablename__ = "candidate_matches"

    id = Column(Integer, primary_key=True, index=True)

    job_id = Column(
        Integer,
        ForeignKey("jobs.id"),
        nullable=False
    )

    candidate_id = Column(
        Integer,
        ForeignKey("candidates.id"),
        nullable=False
    )

    match_percentage = Column(Float, nullable=False)
    rank = Column(Integer, nullable=False)

    matched_skills = Column(JSON, default=list)
    missing_skills = Column(JSON, default=list)

    created_at = Column(DateTime, default=datetime.utcnow)


# ==========================================
# LEARNING ROADMAP TABLE
# ==========================================

class LearningRoadmap(Base):
    __tablename__ = "learning_roadmaps"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)
    role_title = Column(String(255), nullable=False)
    graph_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)


# ==========================================
# ROADMAP PROGRESS TABLE
# ==========================================

class RoadmapProgress(Base):
    __tablename__ = "roadmap_progress"

    id = Column(Integer, primary_key=True, index=True)
    roadmap_id = Column(Integer, ForeignKey("learning_roadmaps.id"), nullable=False)
    node_id = Column(String(128), nullable=False)
    status = Column(String(32), default="todo")
    quiz_score = Column(Float, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ==========================================
# RESOURCE CACHE TABLE
# ==========================================

class ResourceCache(Base):
    __tablename__ = "resource_cache"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String(255), unique=True, index=True, nullable=False)
    payload_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
