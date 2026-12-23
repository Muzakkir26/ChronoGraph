import { MarkerType } from "@xyflow/react";
import type {
  ChatMessage,
  ChronoGraphEdge,
  ChronoGraphNode,
  GraphDataset,
  GraphRelationSentiment,
} from "./types";

interface EdgeOptions {
  id: string;
  source: string;
  target: string;
  relation: string;
  dateLabel: string;
  sentiment?: GraphRelationSentiment;
  summary?: string;
  citationId?: string;
  labelOffsetY?: number;
}

function buildEdge({
  id,
  source,
  target,
  relation,
  dateLabel,
  sentiment = "neutral",
  summary,
  citationId,
  labelOffsetY = 0,
}: EdgeOptions): ChronoGraphEdge {
  const stroke =
    sentiment === "positive"
      ? "#059669"
      : sentiment === "negative"
        ? "#d97706"
        : "#64748b";

  return {
    id,
    type: "relation",
    source,
    target,
    animated: sentiment === "positive",
    label: `${relation} · ${dateLabel}`,
    data: {
      relation,
      dateLabel,
      sentiment,
      summary,
      citationId,
      labelOffsetY,
    },
    style: {
      stroke,
      strokeWidth: 1.85,
      strokeDasharray: sentiment === "negative" ? "6 3" : undefined,
    },
    markerEnd: {
      type: MarkerType.ArrowClosed,
      color: stroke,
      width: 18,
      height: 18,
    },
  };
}

const AWS_GCP_NODES: ChronoGraphNode[] = [
  {
    id: "person-engineer-a",
    type: "person",
    position: { x: 20, y: 15 },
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
    position: { x: 20, y: 175 },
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
    position: { x: 20, y: 335 },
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
    position: { x: 420, y: 15 },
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
    position: { x: 420, y: 175 },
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
    position: { x: 420, y: 335 },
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
  buildEdge({
    id: "e-enga-aws",
    source: "person-engineer-a",
    target: "tech-aws",
    relation: "ARGUED_AGAINST",
    dateLabel: "Mar 2023",
    sentiment: "negative",
    summary:
      "Engineer_A flagged rising AWS ML compute and egress costs in Slack #infra.",
    citationId: "slack-infra-2023-03-14",
    labelOffsetY: -14,
  }),
  buildEdge({
    id: "e-enga-gcp",
    source: "person-engineer-a",
    target: "tech-gcp",
    relation: "ADVOCATED_FOR",
    dateLabel: "Mar 2023",
    sentiment: "positive",
    summary:
      "Engineer_A advocated migrating ML training runs to GCP for lower workload cost.",
    citationId: "slack-infra-2023-03-14",
    labelOffsetY: -16,
  }),
  buildEdge({
    id: "e-engb-gcp",
    source: "person-engineer-b",
    target: "tech-gcp",
    relation: "ARGUED_AGAINST",
    dateLabel: "Apr 2023",
    sentiment: "negative",
    summary:
      "Engineer_B argued against migrating to GCP mid-quarter due to downtime and retraining risk.",
    citationId: "jira-ops-212-2023-04-06",
    labelOffsetY: 16,
  }),
  buildEdge({
    id: "e-engb-aws",
    source: "person-engineer-b",
    target: "tech-aws",
    relation: "EVALUATED",
    dateLabel: "Apr 2023",
    sentiment: "neutral",
    summary:
      "Engineer_B assessed AWS release-window stability before approving phased cutover.",
    citationId: "jira-ops-212-2023-04-06",
    labelOffsetY: 18,
  }),
  buildEdge({
    id: "e-engc-gcp",
    source: "person-engineer-c",
    target: "tech-gcp",
    relation: "ADVOCATED_FOR",
    dateLabel: "Jun 2023",
    sentiment: "positive",
    summary:
      "Engineer_C delivered the initial GCP GPU worker pool rollout via PR #88.",
    citationId: "github-pr-88-2023-06-11",
    labelOffsetY: 16,
  }),
  buildEdge({
    id: "e-engc-tf",
    source: "person-engineer-c",
    target: "tech-terraform",
    relation: "AUTHORED",
    dateLabel: "Jun 2023",
    sentiment: "neutral",
    summary:
      "Engineer_C authored the Terraform modules enabling staged GCP provisioning.",
    citationId: "github-pr-88-2023-06-11",
    labelOffsetY: -12,
  }),
];

const REDIS_NODES: ChronoGraphNode[] = [
  {
    id: "person-alice",
    type: "person",
    position: { x: 20, y: 20 },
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
    position: { x: 20, y: 175 },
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
    position: { x: 20, y: 330 },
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
    position: { x: 420, y: 75 },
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
    position: { x: 420, y: 245 },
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
  buildEdge({
    id: "e-alice-redis",
    source: "person-alice",
    target: "tech-redis",
    relation: "ADVOCATED_FOR",
    dateLabel: "Feb 2025",
    sentiment: "positive",
    summary: "Alice championed Redis adoption for distributed session caching.",
    citationId: "slack-arch-2025-02-14-001",
    labelOffsetY: -12,
  }),
  buildEdge({
    id: "e-sneha-redis",
    source: "person-sneha",
    target: "tech-redis",
    relation: "ADOPTED",
    dateLabel: "Feb 2023",
    sentiment: "positive",
    summary: "Sneha shipped the Redis Cluster adapter in auth-gateway PR #49.",
    citationId: "github-pr-49-2023-02-25",
    labelOffsetY: 14,
  }),
  buildEdge({
    id: "e-sneha-memcached",
    source: "person-sneha",
    target: "tech-memcached",
    relation: "ARGUED_AGAINST",
    dateLabel: "Feb 2023",
    sentiment: "negative",
    summary: "Sneha flagged Memcached key evictions under traffic spikes.",
    citationId: "slack-arch-2023-02-20-005",
    labelOffsetY: -14,
  }),
  buildEdge({
    id: "e-bob-memcached",
    source: "person-bob",
    target: "tech-memcached",
    relation: "ARGUED_AGAINST",
    dateLabel: "Feb 2025",
    sentiment: "negative",
    summary: "Bob argued against keeping Memcached in org/platform architecture notes.",
    citationId: "github-arch-2025-02-21-001",
    labelOffsetY: 14,
  }),
];

const PLATFORM_NODES: ChronoGraphNode[] = [
  {
    id: "person-priya",
    type: "person",
    position: { x: 20, y: 20 },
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
    position: { x: 20, y: 175 },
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
    position: { x: 20, y: 330 },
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
    position: { x: 420, y: 20 },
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
    position: { x: 420, y: 175 },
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
    position: { x: 420, y: 330 },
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
  buildEdge({
    id: "e-priya-pg",
    source: "person-priya",
    target: "tech-postgres",
    relation: "ADVOCATED_FOR",
    dateLabel: "Jul 2023",
    sentiment: "positive",
    summary: "Priya adopted PostgreSQL for relational compliance audit schemas.",
    citationId: "github-pr-95-2023-07-21",
  }),
  buildEdge({
    id: "e-ananya-neo4j",
    source: "person-ananya",
    target: "tech-neo4j",
    relation: "AUTHORED",
    dateLabel: "Aug 2023",
    sentiment: "positive",
    summary: "Ananya created Neo4j constraints and temporal relationship indexes.",
    citationId: "github-pr-103-2023-08-18",
  }),
  buildEdge({
    id: "e-sneha-fastapi",
    source: "person-sneha-api",
    target: "tech-fastapi",
    relation: "ADVOCATED_FOR",
    dateLabel: "Apr 2023",
    sentiment: "positive",
    summary: "Sneha migrated legacy Flask routes to FastAPI with SSE streaming.",
    citationId: "github-pr-68-2023-04-26",
  }),
];

export const DEFAULT_GRAPH_DATASET: GraphDataset = {
  id: "graph-aws-gcp-2023",
  title: "AWS to GCP Migration Entities",
  subtitle: "People & technologies connected with directional temporal edges",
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
