import type { ChatMessage, Citation, MessageSource } from "./types";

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

/**
 * Default conversation thread rendered in the main chat area on load.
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
