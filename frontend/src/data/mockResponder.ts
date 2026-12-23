import type { ChatMessage, Citation, TimelineEntry } from "./types";

interface TopicTemplate {
  keywords: string[];
  content: string;
  timeline: TimelineEntry[];
  highlights: string[];
  citations: Citation[];
  followUps: string[];
}

const TOPIC_TEMPLATES: TopicTemplate[] = [
  {
    keywords: ["aws", "gcp", "cloud", "terraform", "migration", "eks", "gke", "cutover"],
    content:
      "The AWS-to-GCP shift was driven by ML compute/egress costs and executed through staged Terraform rollout PRs after resolving compliance and downtime concerns.",
    timeline: [
      {
        date: "08 Feb 2023",
        summary:
          "Vikram added AWS EKS vs. GCP GKE Autopilot egress benchmark scripts in cloud-benchmarks.",
        citationId: "github-pr-41-2023-02-08",
      },
      {
        date: "18 Mar 2023",
        summary:
          "Priya configured GCP Cloud KMS envelope encryption and IAM audit bindings for SOC2 readiness.",
        citationId: "github-pr-55-2023-03-18",
      },
      {
        date: "05 Jun 2023",
        summary:
          "Ananya decommissioned idle AWS NAT Gateways and EKS worker groups after completing cutover.",
        citationId: "github-pr-88-2023-06-05",
      },
    ],
    highlights: [
      "28% benchmarked GKE egress savings",
      "Cloud KMS & IAM SOC2 controls added first",
      "Blue-green cutover finished on 05 Jun 2023",
    ],
    citations: [
      {
        id: "github-pr-41-2023-02-08",
        source: "github",
        label: "GitHub PR #41",
        timestamp: "2023-02-08 16:20 UTC",
        author: "vikram",
        channelOrRepo: "infotact/cloud-benchmarks",
        excerpt:
          "PR #41: Add load and egress benchmark scripts comparing AWS EKS against GCP GKE Autopilot.",
      },
      {
        id: "github-pr-55-2023-03-18",
        source: "github",
        label: "GitHub PR #55",
        timestamp: "2023-03-18 14:30 UTC",
        author: "priya",
        channelOrRepo: "infotact/security-infra",
        excerpt:
          "PR #55: Add GCP Cloud KMS envelope encryption and IAM audit bindings for SOC2 compliance verification.",
      },
      {
        id: "github-pr-88-2023-06-05",
        source: "github",
        label: "GitHub PR #88",
        timestamp: "2023-06-05 13:20 UTC",
        author: "ananya",
        channelOrRepo: "infotact/cloud-terraform",
        excerpt:
          "PR #88: Decommission idle AWS NAT Gateways and EKS worker groups after completing production cutover to GCP.",
      },
    ],
    followUps: [
      "Who drove the decision to migrate session caching to Redis?",
      "What changed in our FastAPI and Neo4j pipeline?",
    ],
  },
  {
    keywords: ["redis", "memcached", "cache", "caching", "session"],
    content:
      "Session caching moved from Memcached to Redis Cluster so auth sessions could use sliding TTL windows and avoid key evictions during traffic spikes.",
    timeline: [
      {
        date: "20 Feb 2023",
        summary:
          "Sneha reported Memcached evictions in #architecture and advocated adopting Redis.",
        citationId: "slack-arch-2023-02-20-005",
      },
      {
        date: "25 Feb 2023",
        summary:
          "Sneha replaced the Memcached session adapter with a Redis Cluster client in auth-gateway.",
        citationId: "github-pr-49-2023-02-25",
      },
      {
        date: "14 Feb 2025",
        summary:
          "Alice recorded the updated #architecture consensus standardizing on Redis over Memcached.",
        citationId: "slack-arch-2025-02-14-001",
      },
    ],
    highlights: [
      "Eliminated session eviction drops under load",
      "Added Redis sliding TTL windows",
    ],
    citations: [
      {
        id: "slack-arch-2023-02-20-005",
        source: "slack",
        label: "Slack #architecture, 20 Feb",
        timestamp: "2023-02-20 14:10 UTC",
        author: "sneha",
        channelOrRepo: "#architecture",
        excerpt:
          "For the session layer, Memcached is dropping evicted keys during traffic spikes. I advocate adopting Redis instead.",
      },
      {
        id: "github-pr-49-2023-02-25",
        source: "github",
        label: "GitHub PR #49",
        timestamp: "2023-02-25 11:45 UTC",
        author: "sneha",
        channelOrRepo: "infotact/auth-gateway",
        excerpt:
          "PR #49: Replace Memcached session adapter with Redis Cluster client and TTL sliding window.",
      },
      {
        id: "slack-arch-2025-02-14-001",
        source: "slack",
        label: "Slack #architecture, 14 Feb",
        timestamp: "2025-02-14 10:30 UTC",
        author: "Alice",
        channelOrRepo: "#architecture",
        excerpt:
          "Team agreed to migrate session caching from Memcached to Redis.",
      },
    ],
    followUps: [
      "Which engineering decisions superseded earlier architectures?",
      "Why did we switch from AWS to GCP in 2023?",
    ],
  },
  {
    keywords: [
      "fastapi",
      "flask",
      "api",
      "postgres",
      "postgresql",
      "mongo",
      "mongodb",
      "neo4j",
      "graph",
      "ollama",
      "llama",
      "airflow",
      "langchain",
    ],
    content:
      "The engineering platform standardized on FastAPI with Pydantic v2 validation, PostgreSQL for audit logs, Neo4j for timestamped decision graphs, and local Llama 3 via Ollama for extraction.",
    timeline: [
      {
        date: "26 Apr 2023",
        summary:
          "Sneha migrated legacy Flask inference endpoints to FastAPI with Pydantic v2 and SSE streaming.",
        citationId: "github-pr-68-2023-04-26",
      },
      {
        date: "21 Jul 2023",
        summary:
          "Priya implemented the relational audit-log schema in PostgreSQL and removed the MongoDB connector.",
        citationId: "github-pr-95-2023-07-21",
      },
      {
        date: "09 Sep 2023",
        summary:
          "Priya switched triple extraction to local Ollama Llama 3 to keep internal Slack discussions private.",
        citationId: "github-pr-110-2023-09-09",
      },
      {
        date: "14 Oct 2023",
        summary:
          "Vikram added the Apache Airflow ingestion DAG for Slack, GitHub, and Jira histories.",
        citationId: "github-pr-124-2023-10-14",
      },
    ],
    highlights: [
      "FastAPI + Pydantic v2 for typed endpoints",
      "Local Ollama Llama 3 for private extraction",
      "Neo4j temporal indexes + Airflow ingestion",
    ],
    citations: [
      {
        id: "github-pr-68-2023-04-26",
        source: "github",
        label: "GitHub PR #68",
        timestamp: "2023-04-26 17:10 UTC",
        author: "sneha",
        channelOrRepo: "infotact/inference-api",
        excerpt:
          "PR #68: Migrate legacy Flask inference endpoints to FastAPI with Pydantic v2 validation and SSE streaming.",
      },
      {
        id: "github-pr-95-2023-07-21",
        source: "github",
        label: "GitHub PR #95",
        timestamp: "2023-07-21 15:40 UTC",
        author: "priya",
        channelOrRepo: "infotact/audit-service",
        excerpt:
          "PR #95: Implement relational audit-log schema in PostgreSQL and remove experimental MongoDB connector.",
      },
      {
        id: "github-pr-110-2023-09-09",
        source: "github",
        label: "GitHub PR #110",
        timestamp: "2023-09-09 10:25 UTC",
        author: "priya",
        channelOrRepo: "infotact/chronograph-core",
        excerpt:
          "PR #110: Switch triple extraction client from OpenAI GPT-4o to local Ollama Llama 3 for internal Slack privacy.",
      },
      {
        id: "github-pr-124-2023-10-14",
        source: "github",
        label: "GitHub PR #124",
        timestamp: "2023-10-14 11:30 UTC",
        author: "vikram",
        channelOrRepo: "infotact/chronograph-pipelines",
        excerpt:
          "PR #124: Add Apache Airflow nightly DAG to ingest Slack, GitHub, and Jira histories into Neo4j.",
      },
    ],
    followUps: [
      "Why did we switch from AWS to GCP in 2023?",
      "Who pushed for replacing Memcached with Redis?",
    ],
  },
  {
    keywords: ["supersede", "superseded", "lineage", "replaced", "decision"],
    content:
      "Architectural replacements are stored explicitly with dated SUPERSEDES and AFFECTS edges so earlier choices remain auditable.",
    timeline: [
      {
        date: "18 Feb 2025",
        summary:
          "Alice linked the updated caching architecture decision to the prior caching model with a SUPERSEDES edge.",
        citationId: "github-arch-2025-02-18-001",
      },
    ],
    highlights: [
      "Every replacement preserves timestamp and source_id",
    ],
    citations: [
      {
        id: "github-arch-2025-02-18-001",
        source: "github",
        label: "GitHub org/platform, 18 Feb",
        timestamp: "2025-02-18 09:00 UTC",
        author: "Alice",
        channelOrRepo: "org/platform",
        excerpt:
          "The new architecture decision supersedes the previous caching decision.",
      },
    ],
    followUps: [
      "Who drove the decision to migrate session caching to Redis?",
      "What changed in our FastAPI and Neo4j pipeline?",
    ],
  },
];

const FOLLOW_UP_SIGNALS = [
  "who",
  "why",
  "when",
  "risk",
  "concern",
  "worry",
  "detail",
  "more",
  "summarize",
  "summary",
  "source",
  "pr",
  "slack",
  "jira",
];

function buildContextualFollowUp(
  question: string,
  timeLabel: string,
  isoTimestamp: string,
  previousMessages: ChatMessage[],
): ChatMessage | null {
  const normalized = question.toLowerCase();
  const looksLikeFollowUp = FOLLOW_UP_SIGNALS.some((token) =>
    normalized.includes(token),
  );
  if (!looksLikeFollowUp) return null;

  const priorAssistant = [...previousMessages]
    .reverse()
    .find(
      (msg) =>
        msg.role === "assistant" &&
        ((msg.citations && msg.citations.length > 0) ||
          (msg.timeline && msg.timeline.length > 0)),
    );

  if (!priorAssistant) return null;

  const citations = priorAssistant.citations ?? [];
  const authors = Array.from(new Set(citations.map((c) => c.author))).join(", ");
  const sources = citations.map((c) => c.label).join(" · ");

  return {
    id: `msg-assistant-${Date.now()}`,
    role: "assistant",
    createdAt: timeLabel,
    isoTimestamp,
    isMock: true,
    content: `Based on the active conversation context, ${authors ? `contributors ${authors}` : "the team"} recorded ${citations.length} cited source artifact${citations.length === 1 ? "" : "s"}${sources ? ` (${sources})` : ""}. Live Cypher follow-up traversal will expand deeper subgraphs once the backend API is connected.`,
    highlights: priorAssistant.highlights,
    citations,
    followUps: priorAssistant.followUps,
  };
}

export const MOCK_TOPIC_CITATIONS: Citation[] = TOPIC_TEMPLATES.flatMap(
  (topic) => topic.citations,
);

/**
 * Generates a temporary mock assistant reply using indexed fixtures and active thread context.
 */
export function buildMockAssistantResponse(
  question: string,
  timeLabel: string,
  previousMessages: ChatMessage[] = [],
  isoTimestamp = new Date().toISOString(),
): ChatMessage {
  const normalized = question.toLowerCase();
  const matched = TOPIC_TEMPLATES.find((topic) =>
    topic.keywords.some((keyword) => normalized.includes(keyword)),
  );

  if (matched) {
    return {
      id: `msg-assistant-${Date.now()}`,
      role: "assistant",
      createdAt: timeLabel,
      isoTimestamp,
      isMock: true,
      content: matched.content,
      timeline: matched.timeline,
      highlights: matched.highlights,
      citations: matched.citations,
      followUps: matched.followUps,
    };
  }

  const followUpReply = buildContextualFollowUp(
    question,
    timeLabel,
    isoTimestamp,
    previousMessages,
  );
  if (followUpReply) {
    return followUpReply;
  }

  return {
    id: `msg-assistant-${Date.now()}`,
    role: "assistant",
    createdAt: timeLabel,
    isoTimestamp,
    isMock: true,
    content: `Temporary mock response for "${question}". Live FastAPI and Neo4j graph querying is not connected yet — select a topic below or ask about AWS vs. GCP, Redis vs. Memcached, FastAPI, PostgreSQL, or Neo4j.`,
    followUps: [
      "Why did we switch from AWS to GCP in 2023?",
      "Who drove the decision to migrate session caching to Redis?",
      "What changed in our FastAPI and Neo4j pipeline?",
    ],
  };
}
