import { useCallback, useEffect, useMemo, useState } from "react";
import ReactFlow, {
  Background,
  Controls,
  MarkerType,
  Position,
  useEdgesState,
  useNodesState,
} from "reactflow";
import type { Edge, Node } from "reactflow";
import dagre from "dagre";
import "reactflow/dist/style.css";

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ||
  "http://localhost:8000/api/v1";

interface ResourceItem {
  title: string;
  url: string;
  source?: string;
  kind?: "video" | "article";
  skillTag?: string;
}

interface RoadmapNodeData {
  id: string;
  title: string;
  description?: string;
  category?: string;
  status?: "pending" | "in_progress" | "completed" | string;
  estimated_hours?: number;
  skillsCovered?: string[];
}

interface RoadmapResponse {
  id: number;
  candidate_id: number;
  job_id?: number | null;
  target_role?: string;
  readiness_score?: number;
  nodes: RoadmapNodeData[];
  edges: Array<{ source: string; target: string }>;
}

interface TutorResponse {
  explanation?: string;
  checklist?: string[];
  practice_task?: string;
}

interface RoleBlueprint {
  key: string;
  label: string;
  title: string;
  description: string;
  requiredSkills: string[];
  nodes: RoadmapNodeData[];
  edges: Array<{ source: string; target: string }>;
}

// Curated, non-overlapping resources keyed by specific skill/topic
const SKILL_RESOURCE_BANK: Record<string, ResourceItem[]> = {
  python: [
    {
      title: "CS50's Introduction to Programming with Python",
      url: "https://www.youtube.com/watch?v=nLRL_NcnK-4",
      source: "YouTube · Harvard",
      kind: "video",
      skillTag: "Python",
    },
    {
      title: "Real Python — Core Python Tutorials",
      url: "https://realpython.com/",
      source: "Article",
      kind: "article",
      skillTag: "Python",
    },
  ],
  pytorch: [
    {
      title: "Neural Networks: Zero to Hero",
      url: "https://www.youtube.com/watch?v=VMj-3S1tku0",
      source: "YouTube · Andrej Karpathy",
      kind: "video",
      skillTag: "PyTorch",
    },
    {
      title: "PyTorch 60-Minute Blitz",
      url: "https://pytorch.org/tutorials/beginner/deep_learning_60min_blitz.html",
      source: "PyTorch Docs",
      kind: "article",
      skillTag: "PyTorch",
    },
  ],
  nlp: [
    {
      title: "Hugging Face NLP Course",
      url: "https://huggingface.co/learn/nlp-course",
      source: "Course",
      kind: "article",
      skillTag: "NLP",
    },
    {
      title: "The Illustrated Transformer",
      url: "https://jalammar.github.io/illustrated-transformer/",
      source: "Jay Alammar",
      kind: "article",
      skillTag: "NLP",
    },
  ],
  rag: [
    {
      title: "RAG Chunking & Retrieval Walkthrough",
      url: "https://www.youtube.com/results?search_query=RAG+retrieval+augmented+generation+chunking+reranking",
      source: "YouTube",
      kind: "video",
      skillTag: "RAG",
    },
    {
      title: "Anthropic — Contextual Retrieval",
      url: "https://www.anthropic.com/news/contextual-retrieval",
      source: "Article",
      kind: "article",
      skillTag: "RAG",
    },
  ],
  "vector dbs": [
    {
      title: "Vector Databases & HNSW Indexing Explained",
      url: "https://www.youtube.com/results?search_query=vector+database+HNSW+embeddings+tutorial",
      source: "YouTube",
      kind: "video",
      skillTag: "Vector DBs",
    },
    {
      title: "pgvector — Vector Similarity for Postgres",
      url: "https://github.com/pgvector/pgvector",
      source: "Docs",
      kind: "article",
      skillTag: "Vector DBs",
    },
  ],
  "llm fine-tuning": [
    {
      title: "LoRA & QLoRA Fine-Tuning Guide",
      url: "https://www.youtube.com/results?search_query=QLoRA+LoRA+fine+tuning+LLM+tutorial",
      source: "YouTube",
      kind: "video",
      skillTag: "LLM Fine-Tuning",
    },
    {
      title: "Hugging Face PEFT Documentation",
      url: "https://huggingface.co/docs/peft/index",
      source: "Docs",
      kind: "article",
      skillTag: "LLM Fine-Tuning",
    },
  ],
  sql: [
    {
      title: "SQL Indexing, Joins & Query Plans",
      url: "https://www.youtube.com/results?search_query=PostgreSQL+indexing+query+plans+EXPLAIN+ANALYZE",
      source: "YouTube",
      kind: "video",
      skillTag: "SQL",
    },
    {
      title: "Use The Index, Luke — SQL Performance",
      url: "https://use-the-index-luke.com/",
      source: "Guide",
      kind: "article",
      skillTag: "SQL",
    },
  ],
  fastapi: [
    {
      title: "FastAPI Full Course & Async Patterns",
      url: "https://www.youtube.com/results?search_query=FastAPI+async+SQLAlchemy+production+tutorial",
      source: "YouTube",
      kind: "video",
      skillTag: "FastAPI",
    },
    {
      title: "FastAPI Official Documentation",
      url: "https://fastapi.tiangolo.com/",
      source: "Docs",
      kind: "article",
      skillTag: "FastAPI",
    },
  ],
  "system design": [
    {
      title: "Distributed Systems & Caching Architecture",
      url: "https://www.youtube.com/results?search_query=system+design+caching+queues+sharding",
      source: "YouTube",
      kind: "video",
      skillTag: "System Design",
    },
    {
      title: "System Design Primer",
      url: "https://github.com/donnemartin/system-design-primer",
      source: "GitHub Guide",
      kind: "article",
      skillTag: "System Design",
    },
  ],
  docker: [
    {
      title: "Docker Tutorial for Beginners",
      url: "https://www.youtube.com/watch?v=fqMOX6JJhGo",
      source: "YouTube · freeCodeCamp",
      kind: "video",
      skillTag: "Docker",
    },
    {
      title: "Docker Multi-Stage Builds & Best Practices",
      url: "https://docs.docker.com/build/building/multi-stage/",
      source: "Docker Docs",
      kind: "article",
      skillTag: "Docker",
    },
  ],
  kubernetes: [
    {
      title: "Kubernetes Crash Course for Developers",
      url: "https://www.youtube.com/results?search_query=Kubernetes+crash+course+deployments+ingress",
      source: "YouTube",
      kind: "video",
      skillTag: "Kubernetes",
    },
    {
      title: "Kubernetes Concepts Overview",
      url: "https://kubernetes.io/docs/concepts/",
      source: "Official Docs",
      kind: "article",
      skillTag: "Kubernetes",
    },
  ],
  mlops: [
    {
      title: "MLflow & Model Monitoring Walkthrough",
      url: "https://www.youtube.com/results?search_query=MLOps+MLflow+drift+monitoring+tutorial",
      source: "YouTube",
      kind: "video",
      skillTag: "MLOps",
    },
    {
      title: "Made With ML — MLOps",
      url: "https://madewithml.com/",
      source: "Guide",
      kind: "article",
      skillTag: "MLOps",
    },
  ],
  react: [
    {
      title: "React 19 & TypeScript Patterns",
      url: "https://www.youtube.com/results?search_query=React+TypeScript+state+performance+tutorial",
      source: "YouTube",
      kind: "video",
      skillTag: "React",
    },
    {
      title: "React Official Docs — Thinking in React",
      url: "https://react.dev/learn",
      source: "React Docs",
      kind: "article",
      skillTag: "React",
    },
  ],
  typescript: [
    {
      title: "TypeScript Generics & Narrowing",
      url: "https://www.youtube.com/results?search_query=TypeScript+generics+utility+types+tutorial",
      source: "YouTube",
      kind: "video",
      skillTag: "TypeScript",
    },
    {
      title: "TypeScript Handbook",
      url: "https://www.typescriptlang.org/docs/handbook/intro.html",
      source: "TS Docs",
      kind: "article",
      skillTag: "TypeScript",
    },
  ],
  "data pipelines": [
    {
      title: "ETL, dbt & Airflow Data Pipelines",
      url: "https://www.youtube.com/results?search_query=dbt+Airflow+data+engineering+pipeline+tutorial",
      source: "YouTube",
      kind: "video",
      skillTag: "Data Pipelines",
    },
    {
      title: "dbt Documentation",
      url: "https://docs.getdbt.com/docs/introduction",
      source: "dbt Docs",
      kind: "article",
      skillTag: "Data Pipelines",
    },
  ],
  security: [
    {
      title: "OWASP Top 10 & Threat Modeling",
      url: "https://www.youtube.com/results?search_query=OWASP+top+10+application+security+tutorial",
      source: "YouTube",
      kind: "video",
      skillTag: "Security",
    },
    {
      title: "OWASP Top 10 Project",
      url: "https://owasp.org/www-project-top-ten/",
      source: "OWASP",
      kind: "article",
      skillTag: "Security",
    },
  ],
};

const ROLE_BLUEPRINTS: RoleBlueprint[] = [
  {
    key: "ai-ml",
    label: "AI / ML Engineer",
    title: "AI / ML Engineer",
    description: "Python, PyTorch, NLP, LLM Fine-Tuning, RAG, Vector DBs, Docker, MLOps.",
    requiredSkills: ["Python", "PyTorch", "NLP", "LLM Fine-Tuning", "RAG", "Vector DBs", "Docker", "MLOps"],
    nodes: [
      { id: "py", title: "Python & Data Prep", category: "Foundations", estimated_hours: 10, skillsCovered: ["Python"], description: "Clean data pipelines, typing, reproducibility." },
      { id: "pt", title: "PyTorch & Autograd", category: "Modeling", estimated_hours: 18, skillsCovered: ["PyTorch"], description: "Custom datasets, training loops, mixed precision." },
      { id: "nlp", title: "NLP & Transformers", category: "Modeling", estimated_hours: 14, skillsCovered: ["NLP"], description: "Tokenization, attention, embeddings." },
      { id: "vec", title: "Vector DBs", category: "Retrieval", estimated_hours: 10, skillsCovered: ["Vector DBs"], description: "pgvector/FAISS indexing and similarity search." },
      { id: "rag", title: "RAG Pipelines", category: "Retrieval", estimated_hours: 14, skillsCovered: ["RAG"], description: "Chunking, hybrid search, reranking, grounding." },
      { id: "ft", title: "LLM Fine-Tuning", category: "GenAI", estimated_hours: 18, skillsCovered: ["LLM Fine-Tuning"], description: "LoRA/QLoRA adapters and eval suites." },
      { id: "dk", title: "Docker Packaging", category: "Ops", estimated_hours: 8, skillsCovered: ["Docker"], description: "Reproducible GPU/CPU container builds." },
      { id: "mlops", title: "MLOps & Monitoring", category: "Ops", estimated_hours: 12, skillsCovered: ["MLOps"], description: "Versioning, latency tracking, drift alerts." },
    ],
    edges: [
      { source: "py", target: "pt" },
      { source: "pt", target: "nlp" },
      { source: "nlp", target: "vec" },
      { source: "vec", target: "rag" },
      { source: "rag", target: "ft" },
      { source: "ft", target: "dk" },
      { source: "dk", target: "mlops" },
    ],
  },
  {
    key: "backend",
    label: "Backend Engineer",
    title: "Backend Engineer",
    description: "Python, SQL, FastAPI, System Design, Docker, Kubernetes.",
    requiredSkills: ["Python", "SQL", "FastAPI", "System Design", "Docker", "Kubernetes"],
    nodes: [
      { id: "py", title: "Python Internals", category: "Core", estimated_hours: 10, skillsCovered: ["Python"], description: "Asyncio, concurrency, memory & profiling." },
      { id: "sql", title: "SQL & Indexing", category: "Data", estimated_hours: 14, skillsCovered: ["SQL"], description: "Transactions, B-tree indexes, EXPLAIN plans." },
      { id: "api", title: "FastAPI Services", category: "APIs", estimated_hours: 12, skillsCovered: ["FastAPI"], description: "Auth, validation, idempotency, rate limits." },
      { id: "sd", title: "System Design", category: "Architecture", estimated_hours: 20, skillsCovered: ["System Design"], description: "Queues, Redis caching, partitioning, failover." },
      { id: "dk", title: "Docker Containers", category: "Ops", estimated_hours: 8, skillsCovered: ["Docker"], description: "Multi-stage builds and health checks." },
      { id: "k8s", title: "Kubernetes Rollouts", category: "Ops", estimated_hours: 16, skillsCovered: ["Kubernetes"], description: "Deployments, HPA, ingress, observability." },
    ],
    edges: [
      { source: "py", target: "api" },
      { source: "sql", target: "api" },
      { source: "api", target: "sd" },
      { source: "sd", target: "dk" },
      { source: "dk", target: "k8s" },
    ],
  },
  {
    key: "fullstack",
    label: "Full-Stack / Frontend",
    title: "Full-Stack Engineer",
    description: "TypeScript, React, FastAPI, SQL, Docker.",
    requiredSkills: ["TypeScript", "React", "FastAPI", "SQL", "Docker"],
    nodes: [
      { id: "ts", title: "TypeScript Mastery", category: "Frontend", estimated_hours: 10, skillsCovered: ["TypeScript"], description: "Strict types, generics, API contracts." },
      { id: "react", title: "React Architecture", category: "Frontend", estimated_hours: 14, skillsCovered: ["React"], description: "State, caching, Suspense, accessibility." },
      { id: "api", title: "REST / API Layer", category: "Backend", estimated_hours: 12, skillsCovered: ["FastAPI"], description: "Pagination, auth cookies, error boundaries." },
      { id: "sql", title: "Relational Schema", category: "Data", estimated_hours: 10, skillsCovered: ["SQL"], description: "Migrations, relations, query tuning." },
      { id: "dk", title: "Containerized Deploy", category: "Ops", estimated_hours: 8, skillsCovered: ["Docker"], description: "Compose stacks and CI checks." },
    ],
    edges: [
      { source: "ts", target: "react" },
      { source: "react", target: "api" },
      { source: "sql", target: "api" },
      { source: "api", target: "dk" },
    ],
  },
  {
    key: "data-eng",
    label: "Data Engineer",
    title: "Data Engineer",
    description: "Python, SQL, Data Pipelines, Docker, Kubernetes.",
    requiredSkills: ["Python", "SQL", "Data Pipelines", "Docker", "Kubernetes"],
    nodes: [
      { id: "sql", title: "Warehouse SQL", category: "Data", estimated_hours: 14, skillsCovered: ["SQL"], description: "Window functions, SCDs, partitioning." },
      { id: "py", title: "Python Ingestion", category: "Core", estimated_hours: 10, skillsCovered: ["Python"], description: "Connectors, retries, schema validation." },
      { id: "pipe", title: "Orchestrated Pipelines", category: "Pipelines", estimated_hours: 18, skillsCovered: ["Data Pipelines"], description: "Incremental loads, lineage, data tests." },
      { id: "dk", title: "Docker Runners", category: "Ops", estimated_hours: 8, skillsCovered: ["Docker"], description: "Isolated worker images." },
      { id: "k8s", title: "Cluster Scheduling", category: "Ops", estimated_hours: 14, skillsCovered: ["Kubernetes"], description: "CronJobs, secrets, resource quotas." },
    ],
    edges: [
      { source: "sql", target: "pipe" },
      { source: "py", target: "pipe" },
      { source: "pipe", target: "dk" },
      { source: "dk", target: "k8s" },
    ],
  },
  {
    key: "security",
    label: "AppSec / Cloud Security",
    title: "Application Security Engineer",
    description: "Python, Security, Docker, Kubernetes, System Design.",
    requiredSkills: ["Python", "Security", "Docker", "Kubernetes", "System Design"],
    nodes: [
      { id: "sec", title: "OWASP & Threat Models", category: "Security", estimated_hours: 16, skillsCovered: ["Security"], description: "Auth flaws, SSRF, injection, secrets." },
      { id: "py", title: "Secure Tooling", category: "Automation", estimated_hours: 10, skillsCovered: ["Python"], description: "SAST/dependency scanners and triage scripts." },
      { id: "dk", title: "Hardened Images", category: "Containers", estimated_hours: 10, skillsCovered: ["Docker"], description: "Non-root users, distroless, SBOM signing." },
      { id: "k8s", title: "Cluster Guardrails", category: "Platform", estimated_hours: 14, skillsCovered: ["Kubernetes"], description: "RBAC, network policies, admission checks." },
      { id: "sd", title: "Zero-Trust Design", category: "Architecture", estimated_hours: 14, skillsCovered: ["System Design"], description: "mTLS, IAM boundaries, audit trails." },
    ],
    edges: [
      { source: "sec", target: "py" },
      { source: "sec", target: "dk" },
      { source: "dk", target: "k8s" },
      { source: "k8s", target: "sd" },
    ],
  },
];

function normalizeSkill(s: string) {
  return s.trim().toLowerCase();
}

function getResourcesForNode(node: RoadmapNodeData, missingSkills: string[]): ResourceItem[] {
  const covered = (node.skillsCovered ?? []).map(normalizeSkill);
  const titleNorm = normalizeSkill(node.title);
  const results: ResourceItem[] = [];
  const seen = new Set<string>();

  const pushBank = (key: string) => {
    for (const item of SKILL_RESOURCE_BANK[key] ?? []) {
      if (!seen.has(item.url)) {
        seen.add(item.url);
        results.push(item);
      }
    }
  };

  for (const key of Object.keys(SKILL_RESOURCE_BANK)) {
    if (covered.includes(key) || titleNorm.includes(key)) {
      pushBank(key);
    }
  }

  // Append 1 targeted resource for any missing skill not already shown
  for (const m of missingSkills) {
    const k = normalizeSkill(m);
    if (SKILL_RESOURCE_BANK[k] && results.length < 6) {
      const first = SKILL_RESOURCE_BANK[k][0];
      if (!seen.has(first.url)) {
        seen.add(first.url);
        results.push(first);
      }
    }
  }

  return results;
}

function buildPersonalizedRoadmap(
  candidateId: number | null,
  blueprint: RoleBlueprint,
  customTitle: string,
  resumeSkills: string[],
  onlyMissingNodes: boolean
): { roadmap: RoadmapResponse; missingSkills: string[]; readiness: number } {
  const resumeSet = new Set(resumeSkills.map(normalizeSkill));
  const missingSkills = blueprint.requiredSkills.filter((req) => !resumeSet.has(normalizeSkill(req)));
  const matchedCount = blueprint.requiredSkills.length - missingSkills.length;
  const readiness = Math.round((matchedCount / Math.max(blueprint.requiredSkills.length, 1)) * 100);

  const annotatedNodes: RoadmapNodeData[] = blueprint.nodes.map((n) => {
    const covered = n.skillsCovered ?? [];
    const alreadyHas = covered.length > 0 && covered.every((c) => resumeSet.has(normalizeSkill(c)));
    return {
      ...n,
      status: alreadyHas ? "completed" : "pending",
    };
  });

  const activeNodes = onlyMissingNodes
    ? annotatedNodes.filter((n) => n.status !== "completed")
    : annotatedNodes;
  const finalNodes = activeNodes.length > 0 ? activeNodes : annotatedNodes;
  const activeIds = new Set(finalNodes.map((n) => n.id));
  const finalEdges = blueprint.edges.filter((e) => activeIds.has(e.source) && activeIds.has(e.target));

  return {
    missingSkills,
    readiness,
    roadmap: {
      id: 0,
      candidate_id: candidateId ?? 0,
      target_role: customTitle || blueprint.title,
      readiness_score: readiness,
      nodes: finalNodes,
      edges: finalEdges,
    },
  };
}

const NODE_WIDTH = 248;
const NODE_HEIGHT = 104;

function layoutGraph(
  rawNodes: RoadmapNodeData[],
  rawEdges: Array<{ source: string; target: string }>,
  selectedId: string | null
): { nodes: Node[]; edges: Edge[] } {
  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: "LR", nodesep: 54, ranksep: 118 });

  rawNodes.forEach((n) => g.setNode(n.id, { width: NODE_WIDTH, height: NODE_HEIGHT }));
  rawEdges.forEach((e) => {
    if (g.hasNode(e.source) && g.hasNode(e.target)) g.setEdge(e.source, e.target);
  });
  dagre.layout(g);

  const nodes: Node[] = rawNodes.map((n) => {
    const pos = g.node(n.id) || { x: 0, y: 0 };
    const done = n.status === "completed";
    const selected = n.id === selectedId;

    return {
      id: n.id,
      position: { x: pos.x - NODE_WIDTH / 2, y: pos.y - NODE_HEIGHT / 2 },
      sourcePosition: Position.Right,
      targetPosition: Position.Left,
      data: {
        label: (
          <div style={{ textAlign: "left" }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
              <span style={{ fontSize: 10, fontWeight: 700, color: "#7dd3fc", textTransform: "uppercase" }}>
                {n.category || "Step"}
              </span>
              <span
                style={{
                  fontSize: 10,
                  padding: "2px 7px",
                  borderRadius: 999,
                  background: done ? "rgba(34,197,94,0.22)" : "rgba(251,191,36,0.18)",
                  color: done ? "#86efac" : "#fde68a",
                }}
              >
                {done ? "On Resume" : "Gap"}
              </span>
            </div>
            <div style={{ fontWeight: 700, fontSize: 14, color: "#f8fafc", marginTop: 4 }}>{n.title}</div>
            <div style={{ fontSize: 11, color: "#94a3b8", marginTop: 4 }}>
              {n.estimated_hours ? `~${n.estimated_hours} hrs · ` : ""}Click for videos
            </div>
          </div>
        ),
        raw: n,
      },
      style: {
        width: NODE_WIDTH,
        padding: 14,
        borderRadius: 15,
        background: done
          ? "linear-gradient(145deg, rgba(20,83,45,0.65), rgba(15,23,42,0.95))"
          : "linear-gradient(145deg, rgba(30,41,59,0.92), rgba(15,23,42,0.96))",
        border: selected ? "2px solid #f8fafc" : done ? "1.5px solid #22c55e" : "1.5px solid #38bdf8",
      },
    };
  });

  const edges: Edge[] = rawEdges.map((e, i) => ({
    id: `e-${e.source}-${e.target}-${i}`,
    source: e.source,
    target: e.target,
    animated: true,
    markerEnd: { type: MarkerType.ArrowClosed, color: "#38bdf8" },
    style: { stroke: "#38bdf8", strokeWidth: 2 },
  }));

  return { nodes, edges };
}

export default function App() {
  const [roleKey, setRoleKey] = useState<string>("ai-ml");
  const blueprint = useMemo(
    () => ROLE_BLUEPRINTS.find((r) => r.key === roleKey) ?? ROLE_BLUEPRINTS[0],
    [roleKey]
  );

  const [file, setFile] = useState<File | null>(null);
  const [resumeKey, setResumeKey] = useState<string>("none");
  const [candidateId, setCandidateId] = useState<number | null>(null);
  const [skills, setSkills] = useState<string[]>([]);
  const [jobTitle, setJobTitle] = useState<string>(blueprint.title);
  const [jobDescription, setJobDescription] = useState<string>(blueprint.description);
  const [onlyMissingNodes, setOnlyMissingNodes] = useState<boolean>(false);

  const [readiness, setReadiness] = useState<number | null>(null);
  const [missingSkills, setMissingSkills] = useState<string[]>([]);
  const [roadmap, setRoadmap] = useState<RoadmapResponse | null>(null);
  const [selectedNode, setSelectedNode] = useState<RoadmapNodeData | null>(null);
  const [tutor, setTutor] = useState<TutorResponse | null>(null);
  const [resources, setResources] = useState<ResourceItem[]>([]);
  const [resourceFilter, setResourceFilter] = useState<"all" | "video" | "article">("all");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const rawEdges = useMemo(() => roadmap?.edges ?? [], [roadmap]);

  useEffect(() => {
    if (!roadmap?.nodes?.length) {
      setNodes([]);
      setEdges([]);
      return;
    }
    const laidOut = layoutGraph(roadmap.nodes, rawEdges, selectedNode?.id ?? null);
    setNodes(laidOut.nodes);
    setEdges(laidOut.edges);
  }, [roadmap, rawEdges, selectedNode?.id, setNodes, setEdges]);

  const openNode = useCallback(
    (node: RoadmapNodeData, gaps: string[]) => {
      setSelectedNode(node);
      setTutor({
        explanation: `${node.description || "Build a practical project."} Tailored for ${jobTitle}.`,
        checklist: [
          `Implement a small ${node.title} prototype`,
          "Verify edge cases & failure modes",
          "Add a short demo to your portfolio",
        ],
        practice_task: `Complete one focused drill for ${node.title}.`,
      });
      setResources(getResourcesForNode(node, gaps));
    },
    [jobTitle]
  );

  const handleUploadResume = async () => {
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API_BASE}/resume/upload`, { method: "POST", body: form });
      if (!res.ok) throw new Error(`Upload failed (${res.status})`);
      const data = await res.json();
      const extracted: string[] = data.skills ?? data.extracted_skills ?? [];
      setCandidateId(data.candidate_id ?? data.id ?? null);
      setSkills(extracted);
      setResumeKey(`${file.name}-${file.size}-${extracted.join(",")}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Resume upload failed");
    } finally {
      setLoading(false);
    }
  };

  const handleBuildRoadmap = async () => {
    setLoading(true);
    setError(null);
    const built = buildPersonalizedRoadmap(candidateId, blueprint, jobTitle, skills, onlyMissingNodes);
    setReadiness(built.readiness);
    setMissingSkills(built.missingSkills);
    setRoadmap(built.roadmap);
    if (built.roadmap.nodes[0]) {
      openNode(built.roadmap.nodes[0], built.missingSkills);
    }
    setLoading(false);
  };

  const filteredResources = useMemo(() => {
    if (resourceFilter === "all") return resources;
    return resources.filter((r) => r.kind === resourceFilter);
  }, [resources, resourceFilter]);

  return (
    <div style={{ display: "flex", height: "100vh", background: "#060913", color: "#e2e8f0", fontFamily: "system-ui" }}>
      <aside style={{ width: 340, padding: 18, overflowY: "auto", background: "#0b1020", borderRight: "1px solid rgba(148,163,184,0.16)" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
          <h1 style={{ margin: 0, fontSize: 20 }}>HireSense-AI</h1>
          {readiness !== null && (
            <span style={{ padding: "4px 10px", borderRadius: 999, background: "rgba(56,189,248,0.18)", color: "#7dd3fc", fontSize: 12, fontWeight: 700 }}>
              {readiness}% Fit
            </span>
          )}
        </div>

        <div style={{ marginBottom: 14 }}>
          <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 6 }}>1. Resume PDF</div>
          <input
            type="file"
            accept=".pdf"
            onChange={(e) => {
              const next = e.target.files?.[0] ?? null;
              setFile(next);
              if (next) setResumeKey(`${next.name}-${next.size}`);
            }}
            style={{ width: "100%", fontSize: 12 }}
          />
          <button
            onClick={handleUploadResume}
            disabled={!file || loading}
            style={{ marginTop: 8, width: "100%", padding: 9, borderRadius: 9, border: "none", background: "#2563eb", color: "#fff", fontWeight: 700, cursor: "pointer" }}
          >
            Upload Resume
          </button>
          {candidateId !== null && (
            <div style={{ marginTop: 6, fontSize: 12, color: "#4ade80" }}>
              Candidate #{candidateId} · {skills.length} skills detected
            </div>
          )}
        </div>

        <div style={{ marginBottom: 14 }}>
          <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 6 }}>2. Pick Any Role</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 8 }}>
            {ROLE_BLUEPRINTS.map((r) => (
              <button
                key={r.key}
                type="button"
                onClick={() => {
                  setRoleKey(r.key);
                  setJobTitle(r.title);
                  setJobDescription(r.description);
                }}
                style={{
                  fontSize: 11,
                  padding: "5px 8px",
                  borderRadius: 8,
                  cursor: "pointer",
                  border: r.key === roleKey ? "1px solid #38bdf8" : "1px solid rgba(148,163,184,0.25)",
                  background: r.key === roleKey ? "rgba(56,189,248,0.22)" : "#111827",
                  color: "#f8fafc",
                }}
              >
                {r.label}
              </button>
            ))}
          </div>
          <input
            value={jobTitle}
            onChange={(e) => setJobTitle(e.target.value)}
            style={{ width: "100%", padding: 8, borderRadius: 8, border: "1px solid #334155", background: "#060913", color: "#f8fafc", marginBottom: 8, boxSizing: "border-box" }}
          />
          <textarea
            rows={2}
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            style={{ width: "100%", padding: 8, borderRadius: 8, border: "1px solid #334155", background: "#060913", color: "#cbd5e1", fontSize: 12, marginBottom: 8, boxSizing: "border-box" }}
          />
          <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12, marginBottom: 10, cursor: "pointer" }}>
            <input type="checkbox" checked={onlyMissingNodes} onChange={(e) => setOnlyMissingNodes(e.target.checked)} />
            Show only skill-gap nodes in graph
          </label>
          <button
            onClick={handleBuildRoadmap}
            disabled={loading}
            style={{ width: "100%", padding: 10, borderRadius: 9, border: "none", background: "linear-gradient(135deg,#a855f7,#ec4899)", color: "#fff", fontWeight: 700, cursor: "pointer" }}
          >
            Build Personalized Roadmap
          </button>
        </div>

        {missingSkills.length > 0 && (
          <div>
            <div style={{ fontSize: 11, fontWeight: 700, color: "#fbbf24", marginBottom: 6 }}>
              LACKING FOR {jobTitle.toUpperCase()}
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
              {missingSkills.map((m) => (
                <span key={m} style={{ fontSize: 11, padding: "3px 8px", borderRadius: 999, background: "rgba(245,158,11,0.18)", color: "#fde68a" }}>
                  {m}
                </span>
              ))}
            </div>
          </div>
        )}

        {error && <div style={{ color: "#fca5a5", fontSize: 12, marginTop: 8 }}>{error}</div>}
      </aside>

      <main key={`${roleKey}-${resumeKey}`} style={{ flex: 1, position: "relative" }}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onNodeClick={(_, n) => {
            const raw = n.data?.raw as RoadmapNodeData | undefined;
            if (raw) openNode(raw, missingSkills);
          }}
          fitView
          fitViewOptions={{ padding: 0.25 }}
        >
          <Background color="#1e293b" gap={22} />
          <Controls />
        </ReactFlow>
      </main>

      {selectedNode && (
        <aside style={{ width: 360, padding: 18, overflowY: "auto", background: "#0b1020", borderLeft: "1px solid rgba(148,163,184,0.16)" }}>
          <h2 style={{ margin: "0 0 6px", fontSize: 19 }}>{selectedNode.title}</h2>
          <p style={{ fontSize: 13, color: "#94a3b8" }}>{selectedNode.description}</p>

          {tutor && (
            <div style={{ fontSize: 13, marginTop: 12 }}>
              <p style={{ color: "#cbd5e1" }}>{tutor.explanation}</p>
              <div style={{ fontWeight: 700, color: "#7dd3fc", marginTop: 10 }}>Practice</div>
              <p style={{ color: "#cbd5e1" }}>{tutor.practice_task}</p>
            </div>
          )}

          <div style={{ marginTop: 16 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
              <strong style={{ fontSize: 13 }}>Videos & Articles</strong>
              <div style={{ display: "flex", gap: 4 }}>
                {(["all", "video", "article"] as const).map((f) => (
                  <button
                    key={f}
                    type="button"
                    onClick={() => setResourceFilter(f)}
                    style={{
                      fontSize: 10,
                      padding: "3px 7px",
                      borderRadius: 6,
                      border: "1px solid #334155",
                      background: resourceFilter === f ? "#2563eb" : "#111827",
                      color: "#fff",
                      cursor: "pointer",
                    }}
                  >
                    {f}
                  </button>
                ))}
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {filteredResources.map((r, i) => (
                <a
                  key={i}
                  href={r.url}
                  target="_blank"
                  rel="noreferrer"
                  style={{
                    display: "block",
                    padding: 10,
                    borderRadius: 10,
                    textDecoration: "none",
                    background: "#111827",
                    border: "1px solid #1e293b",
                    color: "#f8fafc",
                  }}
                >
                  <div style={{ fontSize: 10, color: "#38bdf8", fontWeight: 700 }}>
                    {r.skillTag ? `${r.skillTag} · ` : ""}{r.source || r.kind}
                  </div>
                  <div style={{ fontSize: 13, fontWeight: 600, marginTop: 2 }}>{r.title}</div>
                </a>
              ))}
            </div>
          </div>
        </aside>
      )}
    </div>
  );
}
