
import re
from typing import Optional


# ==========================================
# TECHNICAL SKILLS DATABASE
# ==========================================

SKILLS_LIST = [
    "Python", "Java", "JavaScript", "TypeScript",
    "C++", "SQL", "HTML", "CSS",
    "React", "Node.js", "Flask", "FastAPI", "Django",
    "REST APIs",
    "Machine Learning", "Deep Learning",
    "Artificial Intelligence", "Generative AI",
    "Natural Language Processing", "NLP",
    "TensorFlow", "PyTorch", "Scikit-learn",
    "HuggingFace", "Transformers",
    "RAG", "LangChain", "LLM",
    "Pandas", "NumPy", "Matplotlib",
    "Git", "GitHub", "Docker",
    "Google Cloud Platform", "AWS",
    "Terraform", "MySQL", "MongoDB",
    "Power BI", "Tableau",
    "CNN", "LSTM", "OpenCV",
    "Data Analysis", "Data Structures"
]


# ==========================================
# RESUME SECTION HEADINGS
# ==========================================

SECTION_NAMES = {
    "education": [
        "education",
        "academic background",
        "educational qualifications"
    ],

    "experience": [
        "work experience",
        "professional experience",
        "employment history",
        "internship experience",
        "experience"
    ],

    "projects": [
        "projects",
        "relevant projects",
        "academic projects"
    ],

    "skills": [
        "technical skills",
        "skills",
        "key skills"
    ],

    "certifications": [
        "certifications",
        "certificates"
    ]
}


# ==========================================
# HELPER: CLEAN RESUME TEXT
# ==========================================

def get_clean_lines(text: str):

    return [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]


# ==========================================
# HELPER: NORMALIZE HEADINGS
# ==========================================

def normalize_heading(line: str):

    return re.sub(
        r'[^a-z ]',
        '',
        line.lower()
    ).strip()


# ==========================================
# 1. EXTRACT EMAIL
# ==========================================

def extract_email(text: str) -> Optional[str]:

    pattern = (
        r'\b[A-Za-z0-9._%+-]+'
        r'@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'
    )

    match = re.search(pattern, text)

    return match.group(0) if match else None


# ==========================================
# 2. EXTRACT PHONE
# ==========================================

def extract_phone(text: str) -> Optional[str]:

    pattern = (
        r'(?<!\d)'
        r'(?:\+?\d{1,3}[\s.-]?)?'
        r'(?:\d[\s.-]?){9,12}\d'
        r'(?!\d)'
    )

    match = re.search(pattern, text)

    if match:
        return re.sub(
            r'[\s.-]',
            '',
            match.group(0)
        )

    return None


# ==========================================
# 3. EXTRACT CANDIDATE NAME
# ==========================================

def extract_name(text: str) -> Optional[str]:

    lines = get_clean_lines(text)

    if not lines:
        return None

    email = extract_email(text)

    for line in lines[:5]:

        # Remove email from contact header
        line = re.sub(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b',
            '',
            line
        )

        # Remove phone numbers
        line = re.sub(
            r'\+?\d[\d\s().-]{7,}\d',
            '',
            line
        )

        # Remove URLs
        line = re.sub(
            r'https?://\S+|www\.\S+|(?:linkedin|github)\.com/\S+',
            '',
            line,
            flags=re.IGNORECASE
        )

        # Remove separators
        line = line.split("|")[0]

        line = re.sub(r'\s+', ' ', line).strip()

        if not line:
            continue

        if re.fullmatch(r"[A-Za-z][A-Za-z .'-]*", line):

            words = line.split()

            if 1 <= len(words) <= 5:
                return line

            # Handle certain PDF extraction cases where
            # the surname is joined directly to the email.
            if len(words) == 1 and email:

                local_part = email.split("@")[0]
                first_email_part = local_part.split(".")[0]

                first_name = words[0]

                if (
                    first_email_part.lower().endswith(first_name.lower())
                    and len(first_email_part) > len(first_name)
                ):

                    surname = first_email_part[:-len(first_name)]

                    return (
                        first_name + " " +
                        surname.capitalize()
                    )

    return None


# ==========================================
# 4. EXTRACT TECHNICAL SKILLS
# ==========================================

def extract_skills(text: str):

    found_skills = []

    for skill in SKILLS_LIST:

        pattern = (
            r'(?<!\w)'
            + re.escape(skill)
            + r'(?!\w)'
        )

        if re.search(
            pattern,
            text,
            re.IGNORECASE
        ):

            found_skills.append(skill)

    return found_skills


# ==========================================
# 5. EXTRACT RESUME SECTIONS
# ==========================================

def extract_section(text: str, section_type: str):

    lines = get_clean_lines(text)

    headings = {}

    for index, line in enumerate(lines):

        cleaned = normalize_heading(line)

        for key, aliases in SECTION_NAMES.items():

            if cleaned in aliases:
                headings[index] = key

    start = None

    for index, heading in headings.items():

        if heading == section_type:
            start = index
            break

    if start is None:
        return []

    section_lines = []

    for index in range(start + 1, len(lines)):

        if index in headings:
            break

        section_lines.append(lines[index])

    return section_lines


# ==========================================
# 6. EXTRACT EDUCATION
# ==========================================

def extract_education(text: str):

    education_lines = extract_section(
        text,
        "education"
    )

    education_text = " ".join(education_lines)

    # Extract degree
    degree_pattern = (
        r'\b(B\.?\s*E\.?|B\.?\s*Tech|M\.?\s*Tech|'
        r'M\.?\s*E\.?|MBA|BCA|MCA|B\.?\s*Sc|'
        r'M\.?\s*Sc|Ph\.?\s*D\.?)\b'
        r'(?:\s+in\s+[^|,\n]+)?'
    )

    degree_match = re.search(
        degree_pattern,
        education_text,
        re.IGNORECASE
    )

    # Extract CGPA
    cgpa_match = re.search(
        r'\bCGPA\s*[:\-]?\s*(\d+(?:\.\d+)?)',
        education_text,
        re.IGNORECASE
    )

    # Extract graduation year from date range
    year_match = re.search(
        r'\b((?:19|20)\d{2})\s*[-–—]\s*((?:19|20)?\d{2})\b',
        education_text
    )

    graduation_year = None

    if year_match:

        graduation_year = year_match.group(2)

        if len(graduation_year) == 2:
            graduation_year = (
                year_match.group(1)[:2]
                + graduation_year
            )

    else:

        years = re.findall(
            r'\b(?:19|20)\d{2}\b',
            education_text
        )

        if years:
            graduation_year = max(years)

    # Extract institution
    institution = None

    for line in education_lines:

        if re.search(
            r'\b(university|college|institute)\b',
            line,
            re.IGNORECASE
        ):

            institution = line
            break

    return {
        "degree": (
            degree_match.group(0).strip()
            if degree_match else None
        ),

        "institution": institution,

        "cgpa": (
            cgpa_match.group(1)
            if cgpa_match else None
        ),

        "graduation_year": graduation_year,

        "details": education_lines
    }


# ==========================================
# 7. EXTRACT WORK EXPERIENCE
# ==========================================

def extract_experience(text: str):

    experience_lines = extract_section(
        text,
        "experience"
    )

    return experience_lines


# ==========================================
# 8. COMPLETE RESUME PARSER
# ==========================================

def parse_resume(text: str):

    candidate_profile = {

        "candidate_name": extract_name(text),

        "email": extract_email(text),

        "phone": extract_phone(text),

        "technical_skills": extract_skills(text),

        "education": extract_education(text),

        "work_experience": extract_experience(text)

    }

    return candidate_profile
