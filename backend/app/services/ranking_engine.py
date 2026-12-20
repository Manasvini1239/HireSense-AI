
import re


# ==========================================
# TEXT PREPROCESSING
# ==========================================

def clean_text(text):
    """Clean and normalize text."""

    if not text:
        return ""

    text = text.lower()
    text = re.sub(r"[^a-z0-9+#.\s]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ==========================================
# SKILL EXTRACTION
# ==========================================

def extract_skills(text):
    """Extract technical skills from text."""

    skills_list = [
        "python", "java", "c++", "c", "javascript",
        "typescript", "react", "node.js", "fastapi",
        "flask", "django", "sql", "mysql", "postgresql",
        "mongodb", "html", "css", "machine learning",
        "deep learning", "artificial intelligence",
        "data science", "nlp", "computer vision",
        "tensorflow", "pytorch", "scikit-learn",
        "pandas", "numpy", "power bi", "tableau",
        "aws", "azure", "google cloud", "docker",
        "kubernetes", "git", "github", "rest api",
        "generative ai", "langchain", "llm",
        "data analysis", "excel"
    ]

    cleaned_text = clean_text(text)

    extracted = []

    for skill in skills_list:

        pattern = r"(?<![a-z0-9+#])" + re.escape(skill.lower()) + r"(?![a-z0-9+#])"

        if re.search(pattern, cleaned_text):
            extracted.append(skill)

    return extracted


# ==========================================
# CANDIDATE MATCHING SCORE
# ==========================================

def calculate_match_score(candidate_skills, required_skills):
    """Calculate candidate skill match percentage."""

    candidate_skills = {
        clean_text(skill)
        for skill in (candidate_skills or [])
    }

    required_skills = {
        clean_text(skill)
        for skill in (required_skills or [])
    }

    if not required_skills:
        return {
            "match_percentage": 0.0,
            "matched_skills": [],
            "missing_skills": []
        }

    matched_skills = sorted(candidate_skills & required_skills)
    missing_skills = sorted(required_skills - candidate_skills)

    score = (
        len(matched_skills) / len(required_skills)
    ) * 100

    return {
        "match_percentage": round(score, 2),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills
    }


# ==========================================
# RANK CANDIDATES
# ==========================================

def rank_candidates(candidates, required_skills):
    """Rank candidates based on their technical skills."""

    ranked_candidates = []

    for candidate in candidates:

        candidate_skills = candidate.get(
            "technical_skills", []
        )

        result = calculate_match_score(
            candidate_skills,
            required_skills
        )

        ranked_candidates.append({
            **candidate,
            **result
        })

    ranked_candidates.sort(
        key=lambda x: x["match_percentage"],
        reverse=True
    )

    for index, candidate in enumerate(
        ranked_candidates, start=1
    ):
        candidate["rank"] = index

    return ranked_candidates


# ==========================================
# RANK RESUME TEXTS
# ==========================================

def rank_resume_texts(resumes, job_description):
    """Extract skills and rank resume texts."""

    required_skills = extract_skills(job_description)

    candidates = []

    for index, resume_text in enumerate(resumes):

        candidate_skills = extract_skills(resume_text)

        candidates.append({
            "candidate_id": index + 1,
            "technical_skills": candidate_skills
        })

    return rank_candidates(
        candidates,
        required_skills
    )
