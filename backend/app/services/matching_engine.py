SKILL_ALIASES = {
    "k8s": "kubernetes",
    "postgres": "postgresql",
    "pg": "postgresql",
    "node": "node.js",
    "nodejs": "node.js",
    "ts": "typescript",
    "js": "javascript",
    "py": "python",
}


def normalize_skill(skill: str) -> str:
    cleaned = skill.strip().lower()
    return SKILL_ALIASES.get(cleaned, cleaned)


def calculate_resume_match(candidate_profile, job_analysis):

    candidate_skills = candidate_profile.get(
        "technical_skills", []
    )

    required_skills = job_analysis.get(
        "required_skills", []
    )

    # Normalized, case-insensitive skill comparison
    candidate_lookup = {
        normalize_skill(skill): skill
        for skill in candidate_skills
        if skill and skill.strip()
    }

    matched_skills = []
    missing_skills = []
    seen_required = set()

    for skill in required_skills:
        if not skill or not skill.strip():
            continue

        normalized = normalize_skill(skill)
        if normalized in seen_required:
            continue
        seen_required.add(normalized)

        if normalized in candidate_lookup:
            matched_skills.append(skill)
        else:
            missing_skills.append(skill)

    total_required = len(seen_required)
    total_matched = len(matched_skills)

    if total_required > 0:
        match_percentage = round(
            (total_matched / total_required) * 100,
            2
        )
    else:
        match_percentage = 0.0

    return {
        "job_title": job_analysis["job_title"],

        "candidate_name": candidate_profile.get(
            "candidate_name"
        ),

        "email": candidate_profile.get("email"),

        "match_percentage": match_percentage,

        "matched_skills": matched_skills,

        "missing_skills": missing_skills,

        "candidate_skills": candidate_skills,

        "required_skills": required_skills,

        "total_required_skills": total_required,

        "total_matched_skills": total_matched
    }
