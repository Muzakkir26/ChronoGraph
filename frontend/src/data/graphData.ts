import { MarkerType } from "@xyflow/react";
import type {
  ChatMessage,
  ChronoGraphEdge,
  ChronoGraphNode,
  GraphDataset,
} from "./types";

function buildEdge(
  id: string,
  source: string,
  target: string,
  relation: string,
  dateLabel: string,
  sentiment: "positive" | "negative" | "neutral" = "neutral",
): ChronoGraphEdge {
  const stroke =
    sentiment === "positive"
      ? "#059669"
      : sentiment === "negative"
        ? "#d97706"
        : "#64748b";

  return {
    id,
    source,
    target,
    type: "smoothstep",
    animated: sentiment === "positive",
    label: `${relation} · ${dateLabel}`,
    data: { relation, dateLabel, sentiment },
    style: { stroke, strokeWidth: 1.75 },
    labelStyle: {
      fontSize: 10,
      fontWeight: 600,
      fontFamily: "var(--font-geist-mono), monospace",
    },
    labelBgPadding: [6, 3],
    labelBgBorderRadius: 6,
    markerEnd: {
      type: MarkerType.ArrowClosed,
      color: stroke,
      width: 16,
      height: 16,
    },
  };
}

const AWS_GCP_NODES: ChronoGraphNode[] = [
  {
    id: "person-engineer-a",
    type: "person",
    position: { x: 20, y: 20 },
    data: {
      entityType: "Person",
      label: "Engineer_A",
      role: "ML Infra Lead",
      summary:
        "Raised AWS ML cost concerns in Slack #infra and advocated evaluating GCP.",
      citationId: "slack-infra-2023-03-14",
    },
  },
  {
    id: "person-engineer-b",
    type: "person",
    position: { x: 20, y: 155 },
    data: {
      entityType: "Person",
      label: "Engineer_B",
      role: "Platform Ops",
      summary:
        "Flagged mid-quarter cutover downtime and team retraining risks in Jira OPS-212.",
      citationId: "jira-ops-212-2023-04-06",
    },
  },
  {
    id: "person-engineer-c",
    type: "person",
    position: { x: 20, y: 290 },
    data: {
      entityType: "Person",
      label: "Engineer_C",
      role: "Cloud Infrastructure",
      summary:
        "Opened GitHub PR #88 to provision GCP GPU worker pools with Terraform.",
      citationId: "github-pr-88-2023-06-11",
    },
  },
  {
    id: "tech-aws",
    type: "technology",
    position: { x: 350, y: 30 },
    data: {
      entityType: "Technology",
      label: "AWS",
      category: "Cloud Provider",
      status: "replaced",
      summary:
        "Legacy cloud host replaced after rising ML workload and egress spend.",
      citationId: "slack-infra-2023-03-14",
    },
  },
  {
    id: "tech-gcp",
    type: "technology",
    position: { x: 350, y: 165 },
    data: {
      entityType: "Technology",
      label: "GCP",
      category: "Cloud Provider",
      status: "adopted",
      summary:
        "Adopted for ML workloads and GKE Autopilot clusters via staged cutover.",
      citationId: "github-pr-88-2023-06-11",
    },
  },
  {
    id: "tech-terraform",
    type: "technology",
    position: { x: 350, y: 300 },
    data: {
      entityType: "Technology",
      label: "Terraform",
      category: "Infrastructure as Code",
      status: "active",
      summary:
        "Provisioned VPC, GKE cluster, and weighted DNS traffic cutover modules.",
      citationId: "github-pr-62-2023-04-10",
    },
  },
];

const AWS_GCP_EDGES: ChronoGraphEdge[] = [
  buildEdge(
    "e-enga-aws",
    "person-engineer-a",
    "tech-aws",
    "ARGUED_AGAINST",
    "Mar 2023",
    "negative",
  ),
  buildEdge(
    "e-enga-gcp",
    "person-engineer-a",
    "tech-gcp",
    "ADVOCATED_FOR",
    "Mar 2023",
    "positive",
  ),
  buildEdge(
    "e-engb-aws",
    "person-engineer-b",
    "tech-aws",
    "EVALUATED",
    "Apr 2023",
    "neutral",
  ),
  buildEdge(
    "e-engc-gcp",
    "person-engineer-c",
    "tech-gcp",
    "ADOPTED",
    "Jun 2023",
    "positive",
  ),
  buildEdge(
    "e-engc-tf",
    "person-engineer-c",
    "tech-terraform",
    "AUTHORED",
    "Jun 2023",
    "neutral",
  ),
];

const REDIS_NODES: ChronoGraphNode[] = [
  {
    id: "person-alice",
    type: "person",
    position: { x: 20, y: 30 },
    data: {
      entityType: "Person",
      label: "Alice",
      role: "Architecture Lead",
      summary:
        "Documented the #architecture team consensus to migrate session caching to Redis.",
      citationId: "slack-arch-2025-02-14-001",
    },
  },
  {
    id: "person-sneha",
    type: "person",
    position: { x: 20, y: 165 },
    data: {
      entityType: "Person",
      label: "Sneha",
      role: "Auth Gateway",
      summary:
        "Replaced the Memcached session adapter with Redis Cluster and sliding TTL windows.",
      citationId: "github-pr-49-2023-02-25",
    },
  },
  {
    id: "person-bob",
    type: "person",
    position: { x: 20, y: 300 },
    data: {
      entityType: "Person",
      label: "Bob",
      role: "Platform Engineer",
      summary:
        "Tracked ARCH-101 migration tasks and argued against retaining Memcached.",
      citationId: "github-arch-2025-02-21-001",
    },
  },
  {
    id: "tech-memcached",
    type: "technology",
    position: { x: 350, y: 75 },
    data: {
      entityType: "Technology",
      label: "Memcached",
      category: "Session Cache",
      status: "replaced",
      summary:
        "Replaced due to key evictions during peak auth traffic bursts.",
      citationId: "github-arch-2025-02-21-001",
    },
  },
  {
    id: "tech-redis",
    type: "technology",
    position: { x: 350, y: 225 },
    data: {
      entityType: "Technology",
      label: "Redis",
      category: "Distributed Cache",
      status: "adopted",
      summary:
        "Standardized for distributed session caching and sliding TTL windows.",
      citationId: "slack-arch-2025-02-14-001",
    },
  },
];

const REDIS_EDGES: ChronoGraphEdge[] = [
  buildEdge(
    "e-alice-redis",
    "person-alice",
    "tech-redis",
    "ADVOCATED_FOR",
    "Feb 2025",
    "positive",
  ),
  buildEdge(
    "e-sneha-redis",
    "person-sneha",
    "tech-redis",
    "ADOPTED",
    "Feb 2023",
    "positive",
  ),
  buildEdge(
    "e-bob-memcached",
    "person-bob",
    "tech-memcached",
    "ARGUED_AGAINST",
    "Feb 2025",
    "negative",
  ),
];

const PLATFORM_NODES: ChronoGraphNode[] = [
  {
    id: "person-priya",
    type: "person",
    position: { x: 20, y: 30 },
    data: {
      entityType: "Person",
      label: "Priya",
      role: "Security & Data",
      summary:
        "Standardized audit logs on PostgreSQL and moved extraction to local Llama 3.",
      citationId: "github-pr-95-2023-07-21",
    },
  },
  {
    id: "person-ananya",
    type: "person",
    position: { x: 20, y: 165 },
    data: {
      entityType: "Person",
      label: "Ananya",
      role: "Graph Architect",
      summary:
        "Initialized Neo4j schema constraints and temporal edge indexes.",
      citationId: "github-pr-103-2023-08-18",
    },
  },
  {
    id: "person-sneha-api",
    type: "person",
    position: { x: 20, y: 300 },
    data: {
      entityType: "Person",
      label: "Sneha",
      role: "API Engineering",
      summary:
        "Migrated legacy Flask inference endpoints to FastAPI with Pydantic v2.",
      citationId: "github-pr-68-2023-04-26",
    },
  },
  {
    id: "tech-postgres",
    type: "technology",
    position: { x: 350, y: 20 },
    data: {
      entityType: "Technology",
      label: "PostgreSQL",
      category: "Relational DB",
      status: "adopted",
      summary: "Selected for relational compliance audit logging over MongoDB.",
      citationId: "github-pr-95-2023-07-21",
    },
  },
  {
    id: "tech-neo4j",
    type: "technology",
    position: { x: 350, y: 155 },
    data: {
      entityType: "Technology",
      label: "Neo4j",
      category: "Graph Database",
      status: "active",
      summary:
        "Stores dated Person, Technology, Decision, and Message triples.",
      citationId: "github-pr-103-2023-08-18",
    },
  },
  {
    id: "tech-fastapi",
    type: "technology",
    position: { x: 350, y: 290 },
    data: {
      entityType: "Technology",
      label: "FastAPI",
      category: "Backend API",
      status: "adopted",
      summary: "Replaced Flask for typed Pydantic endpoints and SSE streaming.",
      citationId: "github-pr-68-2023-04-26",
    },
  },
];

const PLATFORM_EDGES: ChronoGraphEdge[] = [
  buildEdge(
    "e-priya-pg",
    "person-priya",
    "tech-postgres",
    "ADOPTED",
    "Jul 2023",
    "positive",
  ),
  buildEdge(
    "e-ananya-neo4j",
    "person-ananya",
    "tech-neo4j",
    "AUTHORED",
    "Aug 2023",
    "positive",
  ),
  buildEdge(
    "e-sneha-fastapi",
    "person-sneha-api",
    "tech-fastapi",
    "ADOPTED",
    "Apr 2023",
    "positive",
  ),
];

export const DEFAULT_GRAPH_DATASET: GraphDataset = {
  id: "graph-aws-gcp-2023",
  title: "AWS to GCP Migration Entities",
  subtitle: "People & technologies from 2023 cloud migration history",
  nodes: AWS_GCP_NODES,
  edges: AWS_GCP_EDGES,
};

const REDIS_GRAPH_DATASET: GraphDataset = {
  id: "graph-redis-sessions",
  title: "Session Caching Entities",
  subtitle: "People & technologies behind the Memcached to Redis shift",
  nodes: REDIS_NODES,
  edges: REDIS_EDGES,
};

const PLATFORM_GRAPH_DATASET: GraphDataset = {
  id: "graph-platform-stack",
  title: "Core Platform Entities",
  subtitle: "People & technologies across FastAPI, PostgreSQL, and Neo4j",
  nodes: PLATFORM_NODES,
  edges: PLATFORM_EDGES,
};

/**
 * Resolves the Person and Technology graph dataset matching the active thread or messages.
 */
export function getGraphDatasetForThread(
  threadId: string | null,
  messages: ChatMessage[],
): GraphDataset {
  if (threadId === "conv-redis-sessions-2025") {
    return REDIS_GRAPH_DATASET;
  }

  const combinedText = messages
    .map((msg) => msg.content)
    .join(" ")
    .toLowerCase();

  if (
    combinedText.includes("redis") ||
    combinedText.includes("memcached") ||
    combinedText.includes("caching")
  ) {
    return REDIS_GRAPH_DATASET;
  }

  if (
    combinedText.includes("fastapi") ||
    combinedText.includes("postgresql") ||
    combinedText.includes("neo4j")
  ) {
    return PLATFORM_GRAPH_DATASET;
  }

  return DEFAULT_GRAPH_DATASET;
}
