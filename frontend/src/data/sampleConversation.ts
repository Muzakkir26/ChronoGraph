import type {
  ChatMessage,
  Citation,
  ConversationThread,
  MessageSource,
} from "./types";

/**
 * Display labels and styling tokens keyed by source type.
 */
export const SOURCE_BADGE_META: Record<
  MessageSource,
  { name: string; badgeClass: string }
> = {
  slack: {
    name: "Slack",
    badgeClass:
      "border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-300",
  },
  jira: {
    name: "Jira",
    badgeClass:
      "border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300",
  },
  github: {
    name: "GitHub",
    badgeClass:
      "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  },
};

export const INITIAL_CITATIONS: Citation[] = [
  {
    id: "slack-infra-2023-03-14",
    source: "slack",
    label: "Slack #infra, 14 Mar",
    timestamp: "2023-03-14 09:42 UTC",
    author: "Engineer_A",
    channelOrRepo: "#infra",
    excerpt:
      "AWS costs are climbing fast on our training runs; GCP is significantly cheaper for our ML workloads.",
  },
  {
    id: "jira-ops-212-2023-04-06",
    source: "jira",
    label: "Jira OPS-212",
    timestamp: "2023-04-06 15:18 UTC",
    author: "Engineer_B",
    channelOrRepo: "OPS-212",
    excerpt:
      "Hold off on migrating mid-quarter — cutover downtime and team retraining risk slipping the release window.",
  },
  {
    id: "github-pr-88-2023-06-11",
    source: "github",
    label: "GitHub PR #88",
    timestamp: "2023-06-11 18:05 UTC",
    author: "Engineer_C",
    channelOrRepo: "infra/cloud-terraform",
    excerpt:
      "Initial GCP Terraform modules for GPU worker pools and staged traffic cutover.",
  },
];

const REDIS_CITATIONS: Citation[] = [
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
  {
    id: "jira-arch-2025-02-19-001",
    source: "jira",
    label: "Jira ARCH-101",
    timestamp: "2025-02-19 10:00 UTC",
    author: "Bob",
    channelOrRepo: "ARCH-101",
    excerpt:
      "Tracked Alice's Redis adoption proposal and documented migration tasks.",
  },
  {
    id: "github-arch-2025-02-21-001",
    source: "github",
    label: "GitHub org/platform",
    timestamp: "2025-02-21 12:00 UTC",
    author: "Bob",
    channelOrRepo: "org/platform",
    excerpt:
      "Bob argued against keeping Memcached for the proposed caching architecture.",
  },
];

const LINEAGE_CITATIONS: Citation[] = [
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
];

/**
 * Default conversation thread rendered on initial load.
 */
export const INITIAL_CONVERSATION: ChatMessage[] = [
  {
    id: "msg-user-aws-gcp",
    role: "user",
    content:
      "Why did we switch from AWS to GCP in 2023, and what were people worried about?",
    createdAt: "10:14 AM",
  },
  {
    id: "msg-assistant-aws-gcp",
    role: "assistant",
    content:
      "Main concerns raised during the migration were cloud spend on ML workloads, potential cutover downtime, and team retraining.",
    createdAt: "10:14 AM",
    timeline: [
      {
        date: "Mar 2023",
        summary:
          "Engineer_A raised cost concerns about AWS ML workloads and proposed evaluating GCP.",
        citationId: "slack-infra-2023-03-14",
      },
      {
        date: "Apr 2023",
        summary:
          "Engineer_B argued against migrating mid-quarter due to downtime risk and team retraining.",
        citationId: "jira-ops-212-2023-04-06",
      },
      {
        date: "Jun 2023",
        summary:
          "Engineer_C opened the first GCP Terraform PR to start the staged rollout.",
        citationId: "github-pr-88-2023-06-11",
      },
    ],
    citations: INITIAL_CITATIONS,
  },
];

/**
 * Preloaded conversation threads shown in the sidebar history list.
 */
export const INITIAL_CONVERSATION_THREADS: ConversationThread[] = [
  {
    id: "conv-aws-gcp-2023",
    title: "AWS to GCP Migration Concerns",
    topic: "Infrastructure",
    updatedAt: "10:14 AM",
    messages: INITIAL_CONVERSATION,
  },
  {
    id: "conv-redis-sessions-2025",
    title: "Redis Session Cache Decision",
    topic: "Caching",
    updatedAt: "Yesterday",
    messages: [
      {
        id: "msg-user-redis",
        role: "user",
        content: "Who drove the decision to migrate session caching to Redis?",
        createdAt: "Yesterday",
      },
      {
        id: "msg-assistant-redis",
        role: "assistant",
        content:
          "Alice championed adopting Redis to replace Memcached for session caching, with follow-up architecture tracking led by Bob.",
        createdAt: "Yesterday",
        timeline: [
          {
            date: "14 Feb 2025",
            summary:
              "Alice recorded the team agreement in #architecture to adopt Redis and replace Memcached.",
            citationId: "slack-arch-2025-02-14-001",
          },
          {
            date: "19 Feb 2025",
            summary:
              "Jira issue ARCH-101 referenced Alice and Redis in the architecture implementation plan.",
            citationId: "jira-arch-2025-02-19-001",
          },
          {
            date: "21 Feb 2025",
            summary:
              "Bob argued against retaining Memcached in org/platform discussion.",
            citationId: "github-arch-2025-02-21-001",
          },
        ],
        citations: REDIS_CITATIONS,
      },
    ],
  },
  {
    id: "conv-decision-lineage",
    title: "Superseded Cache Architecture",
    topic: "Lineage",
    updatedAt: "Feb 18",
    messages: [
      {
        id: "msg-user-lineage",
        role: "user",
        content: "Which engineering decisions superseded earlier architectures?",
        createdAt: "Feb 18",
      },
      {
        id: "msg-assistant-lineage",
        role: "assistant",
        content:
          "The updated caching architecture decision explicitly superseded the previous caching model via a dated SUPERSEDES edge.",
        createdAt: "Feb 18",
        timeline: [
          {
            date: "18 Feb 2025",
            summary:
              "Alice documented in org/platform that the new caching decision supersedes the prior caching decision.",
            citationId: "github-arch-2025-02-18-001",
          },
        ],
        citations: LINEAGE_CITATIONS,
      },
    ],
  },
];

/**
 * Returns the first citation found across a thread's messages, if any.
 */
export function getFirstCitation(
  messages: ChatMessage[],
): Citation | null {
  for (const message of messages) {
    if (message.citations && message.citations.length > 0) {
      return message.citations[0];
    }
  }
  return null;
}

/**
 * Collects unique citations across a list of messages in conversation order.
 */
export function collectThreadCitations(messages: ChatMessage[]): Citation[] {
  const seen = new Map<string, Citation>();
  for (const message of messages) {
    for (const citation of message.citations ?? []) {
      if (!seen.has(citation.id)) {
        seen.set(citation.id, citation);
      }
    }
  }
  return Array.from(seen.values());
}
