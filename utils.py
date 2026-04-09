import re
import json
import PyPDF2
import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# ─────────────────────────────────────────────
# SKILL DATABASE  (expanded, categorised)
# ─────────────────────────────────────────────
SKILLS_DB = {
    "programming": [
        "python", "java", "c++", "c#", "javascript", "typescript",
        "golang", "rust", "kotlin", "swift", "scala", "r", "matlab",
        "bash", "shell scripting", "perl"
    ],
    "web": [
        "react", "next.js", "vue", "angular", "node.js", "express",
        "html", "css", "tailwind", "graphql", "rest api", "fastapi",
        "flask", "django", "spring boot", "laravel"
    ],
    "data_ml": [
        "machine learning", "deep learning", "nlp", "computer vision",
        "data science", "tensorflow", "pytorch", "keras", "scikit-learn",
        "pandas", "numpy", "matplotlib", "seaborn", "plotly",
        "feature engineering", "model deployment", "mlops",
        "transformers", "llm", "rag", "langchain", "hugging face"
    ],
    "data_engineering": [
        "sql", "mysql", "postgresql", "mongodb", "redis", "cassandra",
        "spark", "hadoop", "kafka", "airflow", "dbt", "snowflake",
        "bigquery", "redshift", "databricks", "etl", "data pipeline",
        "data warehouse"
    ],
    "cloud_devops": [
        "aws", "azure", "gcp", "docker", "kubernetes", "terraform",
        "ansible", "ci/cd", "jenkins", "github actions", "linux",
        "nginx", "microservices", "serverless", "devops"
    ],
    "analytics": [
        "power bi", "tableau", "looker", "excel", "google analytics",
        "a/b testing", "statistics", "hypothesis testing", "data visualization"
    ],
    "soft_skills": [
        "agile", "scrum", "jira", "git", "github", "project management",
        "communication", "leadership", "problem solving", "teamwork"
    ]
}

ALL_SKILLS = [s for skills in SKILLS_DB.values() for s in skills]

SENIORITY_KEYWORDS = {
    "junior":   ["junior", "entry level", "intern", "fresher", "graduate", "trainee"],
    "mid":      ["mid level", "2-4 years", "3 years", "associate", "developer"],
    "senior":   ["senior", "5+ years", "lead", "principal", "staff", "architect"],
    "manager":  ["manager", "director", "vp", "head of", "c-level", "cto", "ceo"]
}

SECTION_PATTERNS = {
    "experience":  r"(work experience|experience|employment|professional experience)(.*?)(education|skills|projects|$)",
    "education":   r"(education|academics|qualifications)(.*?)(experience|skills|projects|certifications|$)",
    "skills":      r"(skills|technical skills|core competencies)(.*?)(experience|education|projects|$)",
    "projects":    r"(projects|personal projects|academic projects)(.*?)(experience|education|skills|$)",
    "certifications": r"(certifications|certificates|licenses)(.*?)(experience|education|skills|$)"
}


# ─────────────────────────────────────────────
# PDF TEXT EXTRACTION
# ─────────────────────────────────────────────
def extract_text(file) -> str:
    """Extract and clean text from a PDF resume."""
    pdf = PyPDF2.PdfReader(file)
    text = ""
    for page in pdf.pages:
        page_text = page.extract_text() or ""
        text += page_text + "\n"
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    return text.lower()


# ─────────────────────────────────────────────
# SKILL EXTRACTION
# ─────────────────────────────────────────────
def extract_skills(text: str) -> list[str]:
    """Extract skills from text using keyword matching."""
    text = text.lower()
    found = set()
    for skill in ALL_SKILLS:
        pattern = r'\b' + re.escape(skill.lower()) + r'\b'
        if re.search(pattern, text):
            found.add(skill)
    return sorted(found)


def extract_skills_by_category(text: str) -> dict:
    """Extract skills grouped by category."""
    text = text.lower()
    result = {}
    for category, skills in SKILLS_DB.items():
        found = []
        for skill in skills:
            pattern = r'\b' + re.escape(skill.lower()) + r'\b'
            if re.search(pattern, text):
                found.append(skill)
        if found:
            result[category] = found
    return result


# ─────────────────────────────────────────────
# SECTION PARSER
# ─────────────────────────────────────────────
def parse_resume_sections(text: str) -> dict:
    """Parse resume into logical sections."""
    sections = {}
    for section, pattern in SECTION_PATTERNS.items():
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        if match:
            sections[section] = match.group(2).strip()[:800]  # cap length
    return sections


# ─────────────────────────────────────────────
# SENIORITY DETECTION
# ─────────────────────────────────────────────
def detect_seniority(text: str) -> str:
    """Detect candidate seniority level from resume text."""
    text = text.lower()
    scores = {level: 0 for level in SENIORITY_KEYWORDS}
    for level, keywords in SENIORITY_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                scores[level] += 1
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "mid"


def detect_years_experience(text: str) -> str:
    """Try to extract years of experience from resume text."""
    matches = re.findall(r'(\d+)\+?\s*years?\s*(of\s*)?(experience|exp)', text, re.IGNORECASE)
    if matches:
        years = max(int(m[0]) for m in matches)
        return f"{years}+ years"
    return "Not specified"


# ─────────────────────────────────────────────
# SCORING
# ─────────────────────────────────────────────
def match_score(resume_skills: list, job_skills: list) -> float:
    """Compute TF-IDF cosine similarity between skill sets."""
    if not resume_skills or not job_skills:
        return 0.0
    resume_text = " ".join(resume_skills)
    job_text = " ".join(job_skills)
    vectorizer = TfidfVectorizer()
    try:
        matrix = vectorizer.fit_transform([resume_text, job_text])
        score = cosine_similarity(matrix)[0][1]
    except Exception:
        score = 0.0
    return round(score * 100, 1)


def ats_score(resume_text: str, job_text: str) -> dict:
    """
    Calculate a multi-dimensional ATS score.
    Returns overall + breakdown across 5 dimensions.
    """
    resume_lower = resume_text.lower()
    job_lower = job_text.lower()

    # 1. Keyword density
    job_words = set(re.findall(r'\b\w{4,}\b', job_lower))
    resume_words = set(re.findall(r'\b\w{4,}\b', resume_lower))
    keyword_overlap = len(job_words & resume_words) / max(len(job_words), 1)
    keyword_score = min(round(keyword_overlap * 200, 1), 100)

    # 2. Skills coverage
    job_skills = extract_skills(job_lower)
    resume_skills = extract_skills(resume_lower)
    skills_coverage = (
        len(set(resume_skills) & set(job_skills)) / max(len(job_skills), 1)
    ) * 100 if job_skills else 50
    skills_score = min(round(skills_coverage, 1), 100)

    # 3. Section completeness
    sections = parse_resume_sections(resume_lower)
    expected = ["experience", "education", "skills"]
    section_score = round(
        (len([s for s in expected if s in sections]) / len(expected)) * 100, 1
    )

    # 4. Contact / formatting signals
    has_email   = bool(re.search(r'\b[\w.+-]+@[\w-]+\.[a-z]{2,}\b', resume_lower))
    has_phone   = bool(re.search(r'\+?[\d\s\-().]{9,15}', resume_lower))
    has_linkedin = "linkedin" in resume_lower or "github" in resume_lower
    format_score = round(((has_email + has_phone + has_linkedin) / 3) * 100, 1)

    # 5. Length / content density (300–900 words is ideal for ATS)
    word_count = len(resume_lower.split())
    if 300 <= word_count <= 900:
        length_score = 100.0
    elif word_count < 300:
        length_score = round((word_count / 300) * 100, 1)
    else:
        length_score = max(round(100 - ((word_count - 900) / 20), 1), 40)

    overall = round(
        keyword_score * 0.25
        + skills_score * 0.35
        + section_score * 0.20
        + format_score * 0.10
        + length_score * 0.10,
        1
    )

    return {
        "overall":  overall,
        "keyword":  keyword_score,
        "skills":   skills_score,
        "sections": section_score,
        "format":   format_score,
        "length":   length_score,
    }


# ─────────────────────────────────────────────
# MATCHED / MISSING SKILLS
# ─────────────────────────────────────────────
def matched_skills(resume_skills: list, job_skills: list) -> list:
    return sorted(set(resume_skills) & set(job_skills))


def missing_skills(resume_skills: list, job_skills: list) -> list:
    return sorted(set(job_skills) - set(resume_skills))


def bonus_skills(resume_skills: list, job_skills: list) -> list:
    """Skills on resume NOT required by job — shows versatility."""
    return sorted(set(resume_skills) - set(job_skills))


# ─────────────────────────────────────────────
# SUGGESTIONS (basic fallback — no AI)
# ─────────────────────────────────────────────
def suggestions(missing: list) -> list:
    tips = {
        "machine learning":   "Complete Andrew Ng's ML Specialization on Coursera.",
        "deep learning":      "Study fast.ai Practical Deep Learning or the DeepLearning.AI courses.",
        "docker":             "Follow the Docker Getting Started guide and containerise a personal project.",
        "kubernetes":         "Take CKA (Certified Kubernetes Administrator) prep on Udemy.",
        "aws":                "Earn AWS Cloud Practitioner certification as a first step.",
        "azure":              "Pursue AZ-900 Microsoft Azure Fundamentals certification.",
        "react":              "Build 3 projects using React; follow the official React docs beta.",
        "sql":                "Practice on LeetCode SQL or Mode Analytics SQL tutorial.",
        "python":             "Complete Python for Everybody (Coursera) or Automate the Boring Stuff.",
        "tensorflow":         "Work through TensorFlow Developer Certificate curriculum.",
        "pytorch":            "Follow PyTorch tutorials on pytorch.org and replicate a paper.",
        "data science":       "Complete IBM Data Science Professional Certificate on Coursera.",
        "git":                "Learn Pro Git (free at git-scm.com) and practice daily commits.",
        "ci/cd":              "Set up GitHub Actions on a personal repo to automate tests/deploys.",
        "llm":                "Explore LangChain docs and build a RAG-based Q&A application.",
    }
    result = []
    for skill in missing:
        if skill in tips:
            result.append(f"**{skill.title()}**: {tips[skill]}")
        else:
            result.append(
                f"**{skill.title()}**: Search for '[{skill}] tutorial 2024' on YouTube or Coursera."
            )
    return result


# ─────────────────────────────────────────────
# CLAUDE AI — COMPREHENSIVE REPORT
# ─────────────────────────────────────────────
def call_claude(system: str, user: str, max_tokens: int = 1200) -> str:
    """Call Claude claude-sonnet-4-20250514 via the Anthropic Messages API."""
    payload = {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": max_tokens,
        "system": system,
        "messages": [{"role": "user", "content": user}]
    }
    try:
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={"Content-Type": "application/json"},
            json=payload,
            timeout=30
        )
        data = response.json()
        return data["content"][0]["text"].strip()
    except Exception as e:
        return f"[AI analysis unavailable: {e}]"


def ai_executive_summary(resume_text: str, job_text: str, score: float) -> str:
    system = (
        "You are an expert technical recruiter writing concise, actionable hiring insights. "
        "Be direct, professional, and candid. Output plain text, no markdown."
    )
    user = (
        f"Job Description (first 600 chars):\n{job_text[:600]}\n\n"
        f"Resume (first 800 chars):\n{resume_text[:800]}\n\n"
        f"Match score: {score}%\n\n"
        "Write a 3-sentence executive summary covering: "
        "(1) overall candidate fit, "
        "(2) strongest qualification, "
        "(3) biggest gap or concern."
    )
    return call_claude(system, user, max_tokens=300)


def ai_interview_questions(missing: list, job_text: str) -> list[str]:
    if not missing:
        missing_str = "none — candidate is a strong technical match"
    else:
        missing_str = ", ".join(missing[:8])

    system = (
        "You are a senior technical interviewer. Generate exactly 5 targeted interview questions. "
        "Return ONLY a JSON array of 5 strings. No preamble, no markdown."
    )
    user = (
        f"Role context: {job_text[:400]}\n"
        f"Missing skills: {missing_str}\n"
        "Generate 5 probing interview questions to assess the candidate's depth "
        "and uncover any skill gaps. Mix behavioural and technical."
    )
    raw = call_claude(system, user, max_tokens=600)
    try:
        # Strip possible markdown fences
        clean = re.sub(r"```[a-z]*", "", raw).strip().strip("`")
        return json.loads(clean)
    except Exception:
        # Fallback: split by newline
        lines = [l.strip().lstrip("0123456789.-) ") for l in raw.split("\n") if l.strip()]
        return [l for l in lines if l][:5]


def ai_hiring_recommendation(score: float, ats: dict, seniority: str, missing: list) -> dict:
    system = (
        "You are a hiring manager giving a final recommendation. "
        "Respond ONLY with a valid JSON object — no extra text."
    )
    user = (
        f"Match score: {score}%\n"
        f"ATS score: {ats['overall']}%\n"
        f"Detected seniority: {seniority}\n"
        f"Missing skills count: {len(missing)}\n"
        f"Missing skills: {', '.join(missing[:6]) if missing else 'none'}\n\n"
        "Return JSON with exactly these keys:\n"
        '{"decision": "Strongly Recommend"|"Recommend"|"Maybe"|"Do Not Recommend", '
        '"confidence": <int 0-100>, '
        '"rationale": "<one sentence>"}'
    )
    raw = call_claude(system, user, max_tokens=200)
    try:
        clean = re.sub(r"```[a-z]*", "", raw).strip().strip("`")
        return json.loads(clean)
    except Exception:
        # Sensible fallback
        if score >= 75:
            decision, conf = "Recommend", 70
        elif score >= 50:
            decision, conf = "Maybe", 55
        else:
            decision, conf = "Do Not Recommend", 65
        return {
            "decision":   decision,
            "confidence": conf,
            "rationale":  "Based on skill match score and ATS analysis."
        }


# ─────────────────────────────────────────────
# BATCH COMPARISON (multiple resumes)
# ─────────────────────────────────────────────
def rank_resumes(resumes: list[dict], job_text: str) -> list[dict]:
    """
    Rank a list of resume dicts {name, text} against a job description.
    Returns list sorted by combined score descending.
    """
    job_skills = extract_skills(job_text)
    results = []
    for r in resumes:
        resume_skills = extract_skills(r["text"])
        skill_match = match_score(resume_skills, job_skills)
        ats = ats_score(r["text"], job_text)
        combined = round(skill_match * 0.6 + ats["overall"] * 0.4, 1)
        results.append({
            "name":        r["name"],
            "skill_match": skill_match,
            "ats_score":   ats["overall"],
            "combined":    combined,
            "matched":     matched_skills(resume_skills, job_skills),
            "missing":     missing_skills(resume_skills, job_skills),
            "seniority":   detect_seniority(r["text"]),
        })
    return sorted(results, key=lambda x: x["combined"], reverse=True)