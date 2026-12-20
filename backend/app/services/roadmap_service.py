import os
import re
from typing import Literal
from pydantic import BaseModel, Field

from app.services.matching_engine import normalize_skill


class RoadmapNode(BaseModel):
    id: str
    title: str
    priority: Literal["must", "nice"] = "must"
    level: int = 1
    prereqs: list[str] = Field(default_factory=list)
    hours: int = 4


class RoadmapEdge(BaseModel):
    source: str
    target: str


class RoadmapGraph(BaseModel):
    role: str
    nodes: list[RoadmapNode]
    edges: list[RoadmapEdge]


def compute_skill_gap(candidate_skills: list[str], required_skills: list[str]) -> dict:
    cand_norm = {normalize_skill(s) for s in (candidate_skills or []) if s}
    missing = []
    matched = []
    seen = set()

    for skill in required_skills or []:
        norm = normalize_skill(skill)
        if not norm or norm in seen:
            continue
        seen.add(norm)
        if norm in cand_norm:
            matched.append(skill)
        else:
            missing.append(skill)

    return {"matched": matched, "missing": missing}


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.strip().lower()).strip("_")
    return slug or "topic"


def _sanitize_dag(graph: RoadmapGraph) -> dict:
    node_ids = {n.id for n in graph.nodes}
    adj: dict[str, list[str]] = {nid: [] for nid in node_ids}
    clean_edges: list[dict[str, str]] = []

    for e in graph.edges:
        if e.source in node_ids and e.target in node_ids and e.source != e.target:
            adj[e.source].append(e.target)
            clean_edges.append({"source": e.source, "target": e.target})

    state: dict[str, int] = {}
    back_edges: set[tuple[str, str]] = set()

    def dfs(u: str):
        state[u] = 1
        for v in adj.get(u, []):
            st = state.get(v, 0)
            if st == 1:
                back_edges.add((u, v))
            elif st == 0:
                dfs(v)
        state[u] = 2

    for nid in node_ids:
        if state.get(nid, 0) == 0:
            dfs(nid)

    final_edges = [
        e for e in clean_edges if (e["source"], e["target"]) not in back_edges
    ]

    return {
        "role": graph.role,
        "nodes": [n.model_dump() for n in graph.nodes],
        "edges": final_edges,
    }


def _fallback_roadmap_graph(role_title: str, missing_skills: list[str]) -> dict:
    nodes: list[RoadmapNode] = []
    edges: list[RoadmapEdge] = []
    prev_id: str | None = None

    for idx, skill in enumerate(missing_skills):
        nid = f"{_slugify(skill)}_{idx + 1}"
        priority: Literal["must", "nice"] = "must" if idx < 4 else "nice"
        prereqs = [prev_id] if prev_id else []
        nodes.append(
            RoadmapNode(
                id=nid,
                title=skill,
                priority=priority,
                level=idx + 1,
                prereqs=prereqs,
                hours=6 if priority == "must" else 4,
            )
        )
        if prev_id:
            edges.append(RoadmapEdge(source=prev_id, target=nid))
        prev_id = nid

    graph = RoadmapGraph(role=role_title, nodes=nodes, edges=edges)
    return _sanitize_dag(graph)


def generate_roadmap_graph(
    role_title: str,
    candidate_skills: list[str],
    missing_skills: list[str],
) -> dict:
    if not missing_skills:
        return {"role": role_title, "nodes": [], "edges": []}

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _fallback_roadmap_graph(role_title, missing_skills)

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        prompt = f"""
Create a prerequisite-ordered learning roadmap DAG for the role "{role_title}".
Candidate already knows: {candidate_skills}
Missing skills to cover: {missing_skills}

Rules:
- Use concise slug IDs (e.g. "sql_joins", "docker_basics").
- Set priority to "must" for core blockers and "nice" for secondary skills.
- Keep `edges` as a directed acyclic graph (no cycles).
- Estimate realistic study `hours` per node (2-16).
"""
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=RoadmapGraph,
                temperature=0.2,
            ),
        )
        parsed = RoadmapGraph.model_validate_json(resp.text)
        return _sanitize_dag(parsed)
    except Exception:
        return _fallback_roadmap_graph(role_title, missing_skills)
