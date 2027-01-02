import type { Citation, MessageSource } from "./types";

/**
 * Sample citation records linking ChronoGraph answers to Slack, Jira, and GitHub message IDs.
 */
export const SAMPLE_CITATIONS: Citation[] = [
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
    id: "github-pr-62-2023-04-10",
    source: "github",
    label: "GitHub PR #62",
    timestamp: "2023-04-10 10:15 UTC",
    author: "vikram",
    channelOrRepo: "infotact/cloud-terraform",
    excerpt:
      "PR #62: Scaffold initial GCP VPC, GKE Autopilot cluster, and Cloud NAT Terraform modules for AWS migration.",
  },
  {
    id: "github-pr-81-2023-05-28",
    source: "github",
    label: "GitHub PR #81",
    timestamp: "2023-05-28 19:05 UTC",
    author: "rohan",
    channelOrRepo: "infotact/cloud-terraform",
    excerpt:
      "PR #81: Configure blue-green DNS weighted traffic cutover from AWS ALB to GCP Cloud Load Balancing.",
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

/**
 * Human-readable display names for supported engineering source systems.
 */
export const CITATION_SOURCE_NAMES: Record<MessageSource, string> = {
  slack: "Slack",
  jira: "Jira",
  github: "GitHub",
};

/**
 * Extracts the YYYY-MM-DD date portion from a citation timestamp when present.
 */
export function formatCitationDate(timestamp: string): string {
  const match = /^\d{4}-\d{2}-\d{2}/.exec(timestamp.trim());
  return match ? match[0] : timestamp;
}

/**
 * Finds a sample citation by its unique message identifier.
 */
export function getSampleCitationById(id: string): Citation | undefined {
  const normalizedId = id.trim();
  if (!normalizedId) return undefined;
  return SAMPLE_CITATIONS.find((citation) => citation.id === normalizedId);
}

/**
 * Returns sample citations matching a specific source platform.
 */
export function getSampleCitationsBySource(source: MessageSource): Citation[] {
  return SAMPLE_CITATIONS.filter((citation) => citation.source === source);
}
