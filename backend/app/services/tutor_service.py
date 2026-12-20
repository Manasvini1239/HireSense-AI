import os
from urllib.parse import quote_plus
import requests
from pydantic import BaseModel

OFFICIAL_DOCS = {
    "python": [{"title": "Python 3 Tutorial", "url": "https://docs.python.org/3/tutorial/"}],
    "sql": [{"title": "PostgreSQL Documentation", "url": "https://www.postgresql.org/docs/"}],
    "postgresql": [{"title": "PostgreSQL Documentation", "url": "https://www.postgresql.org/docs/"}],
    "docker": [{"title": "Docker Docs", "url": "https://docs.docker.com/"}],
    "kubernetes": [{"title": "Kubernetes Docs", "url": "https://kubernetes.io/docs/home/"}],
    "react": [{"title": "React Reference", "url": "https://react.dev/reference/react"}],
    "fastapi": [{"title": "FastAPI Docs", "url": "https://fastapi.tiangolo.com/"}],
    "typescript": [{"title": "TypeScript Handbook", "url": "https://www.typescriptlang.org/docs/"}],
}


class QuizQuestion(BaseModel):
    question: str
    options: list[str]
    answer_index: int
    explanation: str


class TutorPayload(BaseModel):
    explanation: str
    checklist: list[str]
    practice_task: str
    quiz: list[QuizQuestion]


def get_node_resources(node_key: str, topic_title: str) -> dict:
    key = node_key.lower().replace("_", " ")
    docs = []
    seen_urls = set()
    for k, items in OFFICIAL_DOCS.items():
        if k in key or k in topic_title.lower():
            for item in items:
                if item["url"] not in seen_urls:
                    seen_urls.add(item["url"])
                    docs.append(item)

    if not docs:
        docs.append({
            "title": f"{topic_title} (MDN / Web Search)",
            "url": f"https://www.google.com/search?q={quote_plus(topic_title + ' official documentation')}",
        })

    videos = []
    yt_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    if yt_key:
        try:
            r = requests.get(
                "https://www.googleapis.com/youtube/v3/search",
                params={
                    "part": "snippet",
                    "q": f"{topic_title} tutorial",
                    "type": "video",
                    "maxResults": 3,
                    "key": yt_key,
                },
                timeout=10,
            )
            if r.ok:
                for item in r.json().get("items", []):
                    vid = item["id"].get("videoId")
                    if vid:
                        videos.append({
                            "title": item["snippet"]["title"],
                            "channel": item["snippet"]["channelTitle"],
                            "url": f"https://www.youtube.com/watch?v={vid}",
                        })
        except Exception:
            videos = []

    if not videos:
        videos.append({
            "title": f"Search YouTube: {topic_title} crash course",
            "channel": "YouTube Search",
            "url": f"https://www.youtube.com/results?search_query={quote_plus(topic_title + ' tutorial')}",
        })

    return {"node": node_key, "docs": docs, "videos": videos}


def _fallback_tutor_payload(topic_title: str, role_title: str, candidate_skills: list[str]) -> dict:
    known = ", ".join(candidate_skills[:5]) if candidate_skills else "your existing fundamentals"
    payload = TutorPayload(
        explanation=(
            f"To bridge the gap for {role_title}, focus on {topic_title} in practical, production terms. "
            f"Connect concepts back to {known} so you can map inputs, failure modes, and trade-offs quickly.\n\n"
            f"Start by reading the core definitions, building one small working example, and verifying edge cases "
            f"before moving to the next node in your flowchart."
        ),
        checklist=[
            f"Understand core terminology and when to use {topic_title}",
            "Implement one minimal example from scratch",
            "Check common errors, logs, or performance bottlenecks",
        ],
        practice_task=f"Spend 10 minutes writing a small snippet or config demonstrating {topic_title} for a {role_title} workflow.",
        quiz=[
            QuizQuestion(
                question=f"What is the best first step when learning {topic_title} for a job?",
                options=[
                    "Build a small working example and verify edge cases",
                    "Memorize every flag without running code",
                    "Skip fundamentals and copy unrelated snippets",
                ],
                answer_index=0,
                explanation="Hands-on verification builds retention and exposes real failure modes.",
            )
        ],
    )
    return payload.model_dump()


def teach_node(topic_title: str, role_title: str, candidate_skills: list[str]) -> dict:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _fallback_tutor_payload(topic_title, role_title, candidate_skills)

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        prompt = f"""
Act as a concise technical tutor for a candidate targeting "{role_title}".
Candidate already knows: {candidate_skills}
Teach this missing topic: "{topic_title}".

Include:
1. A clear 2-paragraph explanation connected to what they already know.
2. 3-4 checklist items.
3. A 10-minute hands-on practice task.
4. 2 multiple-choice quiz questions.
"""
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=TutorPayload,
                temperature=0.3,
            ),
        )
        return TutorPayload.model_validate_json(resp.text).model_dump()
    except Exception:
        return _fallback_tutor_payload(topic_title, role_title, candidate_skills)
