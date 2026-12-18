import type { ChatMessage, Citation, TimelineEntry } from "./types";

interface TopicTemplate {
  keywords: string[];
  content: string;
  timeline: TimelineEntry[];
  citations: Citation[];
}

const TOPIC_TEMPLATES: TopicTemplate[] = [
  {
    keywords: ["aws", "gcp", "cloud", "terraform", "migration", "eks", "gke"],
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
  },
  {
    keywords: ["redis", "memcached", "cache", "caching", "session"],
    content:
      "Session caching moved from Memcached to Redis Cluster so auth sessions could use sliding TTL windows and survive node restarts.",
    timeline: [
      {
        date: "25 Feb 2023",
        summary:
          "Sneha replaced the Memcached session adapter with a Redis Cluster client in auth-gateway.",
        citationId: "github-pr-49-2023-02-25",
      },
      {
        date: "14 Feb 2025",
        summary:
          "Alice recorded the #architecture consensus to standardize on Redis over Memcached.",
        citationId: "slack-arch-2025-02-14-001",
      },
    ],
    citations: [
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
  },
  {
    keywords: ["fastapi", "flask", "api", "postgres", "postgresql", "mongo", "mongodb", "neo4j", "graph"],
    content:
      "Backend services standardized on FastAPI with Pydantic validation, PostgreSQL for relational audit logs, and Neo4j for timestamped decision graphs.",
    timeline: [
      {
        date: "26 Apr 2023",
        summary:
          "Sneha migrated Flask inference endpoints to FastAPI with Pydantic v2 validation and SSE streaming.",
        citationId: "github-pr-68-2023-04-26",
      },
      {
        date: "21 Jul 2023",
        summary:
          "Priya implemented the relational audit-log schema in PostgreSQL and removed the MongoDB connector.",
        citationId: "github-pr-95-2023-07-21",
      },
      {
        date: "18 Aug 2023",
        summary:
          "Ananya initialized Neo4j schema constraints and temporal edge indexes for person-technology decisions.",
        citationId: "github-pr-103-2023-08-18",
      },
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
        id: "github-pr-103-2023-08-18",
        source: "github",
        label: "GitHub PR #103",
        timestamp: "2023-08-18 12:00 UTC",
        author: "ananya",
        channelOrRepo: "infotact/chronograph-core",
        excerpt:
          "PR #103: Initialize Neo4j schema constraints and temporal edge indexes for person-technology decisions.",
      },
    ],
  },
];

/**
 * Generates an assistant reply using indexed engineering history fixtures when keywords match.
 */
export function buildMockAssistantResponse(
  question: string,
  timeLabel: string,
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
      content: matched.content,
      timeline: matched.timeline,
      citations: matched.citations,
    };
  }

  return {
    id: `msg-assistant-${Date.now()}`,
    role: "assistant",
    createdAt: timeLabel,
    content: `Received your question: "${question}". Live backend graph querying is not connected yet — try asking about AWS vs. GCP, Redis vs. Memcached, FastAPI, PostgreSQL, or Neo4j to preview timeline answers and clickable citations.`,
  };
}
