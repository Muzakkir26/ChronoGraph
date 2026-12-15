import type { NodeLabel, StarterPrompt } from "./types";

/**
 * Sample temporal queries shown in the Day 1 scaffold and Week 1 chat UI.
 */
export const STARTER_PROMPTS: StarterPrompt[] = [
  {
    id: "aws-to-gcp-2023",
    question:
      "Why did we move from AWS to GCP in 2023, and what were people worried about?",
    topic: "Infrastructure Migration",
    timeframe: "Mar 2023 – Jun 2023",
  },
  {
    id: "memcached-to-redis-2025",
    question: "Who drove the decision to migrate session caching to Redis?",
    topic: "Caching Architecture",
    timeframe: "Feb 2025",
  },
  {
    id: "decision-history-summary",
    question: "Which engineering decisions superseded earlier architectures?",
    topic: "Decision Lineage",
    timeframe: "All Time",
  },
];

/**
 * Graph entity labels defined in `docs/neo4j-schema.md`.
 */
export const GRAPH_NODE_LABELS: ReadonlyArray<{
  label: NodeLabel;
  description: string;
}> = [
  { label: "Person", description: "Engineers advocating, arguing, or authoring" },
  { label: "Technology", description: "Platforms, frameworks, and tools affected" },
  { label: "Decision", description: "Dated architectural choices and status" },
  { label: "Message", description: "Original Slack, GitHub, and Jira citations" },
];
