import type {
  ChatMessage,
  TimelineDataset,
  TimelineEvent,
} from "./types";

/**
 * Sorts timeline events chronologically by ISO date (`asc` = oldest first, `desc` = newest first).
 */
export function sortTimelineEvents(
  events: TimelineEvent[],
  order: "asc" | "desc" = "asc",
): TimelineEvent[] {
  return [...events].sort((a, b) => {
    const timeA = Date.parse(a.date);
    const timeB = Date.parse(b.date);

    if (!Number.isNaN(timeA) && !Number.isNaN(timeB) && timeA !== timeB) {
      return order === "asc" ? timeA - timeB : timeB - timeA;
    }

    const fallback = a.date.localeCompare(b.date);
    return order === "asc" ? fallback : -fallback;
  });
}

// Intentionally stored out of chronological order so timeline sorting is verified end-to-end.
const RAW_AWS_GCP_EVENTS: TimelineEvent[] = [
  {
    id: "tl-2023-06-11",
    date: "2023-06-11",
    displayDate: "11 Jun 2023",
    monthLabel: "Jun 2023",
    person: "Engineer_C",
    personRole: "Cloud Infrastructure",
    event:
      "Opened the first GCP Terraform PR #88 to provision GPU worker pools and begin the staged cutover.",
    technologies: ["GCP", "Terraform"],
    relation: "ADOPTED",
    source: "github",
    sourceLabel: "GitHub PR #88",
    citationId: "github-pr-88-2023-06-11",
  },
  {
    id: "tl-2023-03-14",
    date: "2023-03-14",
    displayDate: "14 Mar 2023",
    monthLabel: "Mar 2023",
    person: "Engineer_A",
    personRole: "ML Infra Lead",
    event:
      "Raised cost concerns about AWS ML workloads in #infra and advocated evaluating GCP.",
    technologies: ["AWS", "GCP"],
    relation: "ADVOCATED_FOR",
    source: "slack",
    sourceLabel: "Slack #infra",
    citationId: "slack-infra-2023-03-14",
  },
  {
    id: "tl-2023-04-06",
    date: "2023-04-06",
    displayDate: "06 Apr 2023",
    monthLabel: "Apr 2023",
    person: "Engineer_B",
    personRole: "Platform Ops",
    event:
      "Argued against migrating mid-quarter due to cutover downtime and team retraining risks.",
    technologies: ["AWS", "GCP"],
    relation: "ARGUED_AGAINST",
    source: "jira",
    sourceLabel: "Jira OPS-212",
    citationId: "jira-ops-212-2023-04-06",
  },
];

const RAW_REDIS_EVENTS: TimelineEvent[] = [
  {
    id: "tl-2025-02-21",
    date: "2025-02-21",
    displayDate: "21 Feb 2025",
    monthLabel: "Feb 2025",
    person: "Bob",
    personRole: "Platform Engineer",
    event:
      "Argued against keeping Memcached for the updated caching architecture.",
    technologies: ["Memcached"],
    relation: "ARGUED_AGAINST",
    source: "github",
    sourceLabel: "GitHub org/platform",
    citationId: "github-arch-2025-02-21-001",
  },
  {
    id: "tl-2023-02-25",
    date: "2023-02-25",
    displayDate: "25 Feb 2023",
    monthLabel: "Feb 2023",
    person: "Sneha",
    personRole: "Auth Gateway",
    event:
      "Replaced the Memcached session adapter with a Redis Cluster client and sliding TTL.",
    technologies: ["Memcached", "Redis"],
    relation: "ADOPTED",
    source: "github",
    sourceLabel: "GitHub PR #49",
    citationId: "github-pr-49-2023-02-25",
  },
  {
    id: "tl-2025-02-14",
    date: "2025-02-14",
    displayDate: "14 Feb 2025",
    monthLabel: "Feb 2025",
    person: "Alice",
    personRole: "Architecture Lead",
    event:
      "Recorded #architecture consensus to standardize distributed session caching on Redis.",
    technologies: ["Redis", "Memcached"],
    relation: "ADVOCATED_FOR",
    source: "slack",
    sourceLabel: "Slack #architecture",
    citationId: "slack-arch-2025-02-14-001",
  },
];

const RAW_PLATFORM_EVENTS: TimelineEvent[] = [
  {
    id: "tl-2023-08-18",
    date: "2023-08-18",
    displayDate: "18 Aug 2023",
    monthLabel: "Aug 2023",
    person: "Ananya",
    personRole: "Graph Architect",
    event:
      "Initialized Neo4j constraints and temporal indexes for decision tracking.",
    technologies: ["Neo4j"],
    relation: "ADOPTED",
    source: "github",
    sourceLabel: "GitHub PR #103",
    citationId: "github-pr-103-2023-08-18",
  },
  {
    id: "tl-2023-04-26",
    date: "2023-04-26",
    displayDate: "26 Apr 2023",
    monthLabel: "Apr 2023",
    person: "Sneha",
    personRole: "API Engineering",
    event:
      "Migrated legacy Flask inference routes to FastAPI with Pydantic v2 validation.",
    technologies: ["FastAPI"],
    relation: "ADVOCATED_FOR",
    source: "github",
    sourceLabel: "GitHub PR #68",
    citationId: "github-pr-68-2023-04-26",
  },
  {
    id: "tl-2023-07-21",
    date: "2023-07-21",
    displayDate: "21 Jul 2023",
    monthLabel: "Jul 2023",
    person: "Priya",
    personRole: "Security & Data",
    event:
      "Implemented relational audit logs in PostgreSQL and removed the MongoDB connector.",
    technologies: ["PostgreSQL"],
    relation: "ADOPTED",
    source: "github",
    sourceLabel: "GitHub PR #95",
    citationId: "github-pr-95-2023-07-21",
  },
];

export const DEFAULT_TIMELINE_DATASET: TimelineDataset = {
  id: "timeline-aws-gcp-2023",
  title: "AWS to GCP Decision Timeline",
  subtitle: "Chronological events from March, April, and June 2023",
  events: RAW_AWS_GCP_EVENTS,
};

const REDIS_TIMELINE_DATASET: TimelineDataset = {
  id: "timeline-redis-sessions",
  title: "Session Caching Timeline",
  subtitle: "Chronological Memcached-to-Redis architecture events",
  events: RAW_REDIS_EVENTS,
};

const PLATFORM_TIMELINE_DATASET: TimelineDataset = {
  id: "timeline-platform-stack",
  title: "Core Platform Timeline",
  subtitle: "Chronological FastAPI, PostgreSQL, and Neo4j milestones",
  events: RAW_PLATFORM_EVENTS,
};

/**
 * Resolves the timeline dataset matching the active thread or conversation messages.
 */
export function getTimelineDatasetForThread(
  threadId: string | null,
  messages: ChatMessage[],
): TimelineDataset {
  if (threadId === "conv-redis-sessions-2025") {
    return REDIS_TIMELINE_DATASET;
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
    return REDIS_TIMELINE_DATASET;
  }

  if (
    combinedText.includes("fastapi") ||
    combinedText.includes("postgresql") ||
    combinedText.includes("neo4j")
  ) {
    return PLATFORM_TIMELINE_DATASET;
  }

  return DEFAULT_TIMELINE_DATASET;
}
