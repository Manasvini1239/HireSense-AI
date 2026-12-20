
import re

from app.services.resume_parser import SKILLS_LIST


def extract_job_skills(description: str):
    found_skills = []

    for skill in SKILLS_LIST:
        pattern = r"(?<!\w)" + re.escape(skill) + r"(?!\w)"

        if re.search(pattern, description, re.IGNORECASE):
            found_skills.append(skill)

    return found_skills


def extract_experience_required(description: str):
    patterns = [
        r"(\d+\+?\s*(?:to|-)\s*\d+\s+years?)",
        r"(\d+\+?\s+years?)",
        r"(\d+\+?\s+year(?:s)?\s+of\s+experience)",
    ]

    for pattern in patterns:
        match = re.search(pattern, description, re.IGNORECASE)

        if match:
            return match.group(0)

    return "Not specified"


def analyze_job_description(
    job_title: str,
    description: str,
    manual_skills=None
):
    detected_skills = extract_job_skills(description)

    manual_skills = manual_skills or []

    all_skills = []
    seen = set()

    for skill in detected_skills + manual_skills:
        skill = skill.strip()

        if skill and skill.lower() not in seen:
            all_skills.append(skill)
            seen.add(skill.lower())

    return {
        "job_title": job_title,
        "required_skills": all_skills,
        "detected_skills": detected_skills,
        "missing_from_description": [
            skill for skill in manual_skills
            if skill.strip().lower() not in
            [item.lower() for item in detected_skills]
        ],
        "experience_required": extract_experience_required(
            description
        ),
        "total_required_skills": len(all_skills)
    }
