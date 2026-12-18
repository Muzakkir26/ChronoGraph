import type {
  NodeLabel,
  RelationType,
  SourceChannelInfo,
  StarterPrompt,
} from "./types";

/**
 * Sample temporal queries displayed in the chat interface.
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

/**
 * Allowed relationship types defined in `docs/neo4j-schema.md`.
 */
export const GRAPH_RELATIONS: ReadonlyArray<{
  type: RelationType;
  pattern: string;
}> = [
  { type: "AUTHORED", pattern: "Person -> Message" },
  { type: "MADE", pattern: "Person -> Decision" },
  { type: "AFFECTS", pattern: "Decision -> Technology" },
  { type: "EVIDENCED_BY", pattern: "Decision -> Message" },
  { type: "SUPERSEDES", pattern: "Decision -> Decision" },
  { type: "MENTIONS", pattern: "Message -> Person | Technology" },
  { type: "ADVOCATED_FOR", pattern: "Person -> Technology" },
  { type: "ARGUED_AGAINST", pattern: "Person -> Technology" },
];

/**
 * Engineering source channels indexed into the ChronoGraph knowledge graph.
 */
export const INDEXED_SOURCE_CHANNELS: SourceChannelInfo[] = [
  {
    id: "source-slack-infra",
    source: "slack",
    name: "#infra & #architecture",
    summary:
      "Design debates, cost discussions, and architecture agreements timestamped per message.",
    sampleQuestion:
      "What concerns were raised in Slack before the cloud migration?",
  },
  {
    id: "source-github-platform",
    source: "github",
    name: "org/platform & infra/cloud-terraform",
    summary:
      "Pull requests, implementation handoffs, and superseding architecture commits.",
    sampleQuestion:
      "Which pull requests implemented the GCP rollout and caching updates?",
  },
  {
    id: "source-jira-ops",
    source: "jira",
    name: "OPS-212 & ARCH-101",
    summary:
      "Release risk assessments, migration blockers, and accepted technology tickets.",
    sampleQuestion:
      "What migration risks were logged in Jira tickets?",
  },
];
