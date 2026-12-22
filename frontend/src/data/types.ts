/**
 * Shared TypeScript contracts for the ChronoGraph frontend.
 * Aligned with backend/graph contracts in `graph/contracts/triple_contract.json`.
 */

import type { Edge, Node } from "@xyflow/react";

export type NodeLabel = "Person" | "Technology" | "Decision" | "Message";

export type RelationType =
  | "AUTHORED"
  | "MADE"
  | "AFFECTS"
  | "EVIDENCED_BY"
  | "SUPERSEDES"
  | "MENTIONS"
  | "ADVOCATED_FOR"
  | "ARGUED_AGAINST";

export type DecisionAction = "adopted" | "replaced" | "rejected" | "evaluated";

export type MessageSource = "slack" | "github" | "jira";

export type NavSectionId = "chat" | "graph" | "timeline" | "sources";

export interface MessageRecord {
  id: string;
  source: MessageSource;
  channel_or_repo: string;
  author: string;
  timestamp: string;
  text: string;
  url?: string | null;
}

export interface EntityRef {
  label: NodeLabel;
  id: string;
  name?: string;
  summary?: string;
  status?: string;
  category?: string;
  role?: string;
}

export interface Triple {
  subject: EntityRef;
  relation: RelationType;
  object: EntityRef;
  timestamp: string;
  source_id: string;
  action?: DecisionAction;
}

export interface ExtractionRecord {
  message: MessageRecord;
  triples: Triple[];
}

export interface Citation {
  id: string;
  source: MessageSource;
  label: string;
  timestamp: string;
  author: string;
  channelOrRepo: string;
  excerpt: string;
  url?: string;
}

export interface TimelineEntry {
  date: string;
  summary: string;
  citationId?: string;
}

export type TimelineEventAction =
  | "ADVOCATED_FOR"
  | "ARGUED_AGAINST"
  | "ADOPTED"
  | "REPLACED"
  | "EVALUATED";

export interface TimelineEvent {
  id: string;
  date: string;
  displayDate: string;
  monthLabel: string;
  person: string;
  personRole: string;
  event: string;
  technologies: string[];
  relation: TimelineEventAction;
  source: MessageSource;
  sourceLabel: string;
  citationId?: string;
}

export interface TimelineDataset {
  id: string;
  title: string;
  subtitle: string;
  events: TimelineEvent[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  isoTimestamp?: string;
  timeline?: TimelineEntry[];
  highlights?: string[];
  citations?: Citation[];
  followUps?: string[];
  triples?: Triple[];
  isMock?: boolean;
}

export interface ChatErrorState {
  threadId: string | null;
  message: string;
  failedQuestion: string;
}

export interface ConversationThread {
  id: string;
  title: string;
  topic: string;
  updatedAt: string;
  messages: ChatMessage[];
}

export interface StarterPrompt {
  id: string;
  question: string;
  topic: string;
  timeframe: string;
}

export interface SourceChannelInfo {
  id: string;
  source: MessageSource;
  name: string;
  summary: string;
  sampleQuestion: string;
}

export type TechnologyStatus = "adopted" | "replaced" | "evaluated" | "active";

export interface PersonNodeData extends Record<string, unknown> {
  entityType: "Person";
  label: string;
  role: string;
  summary: string;
  citationId?: string;
}

export interface TechnologyNodeData extends Record<string, unknown> {
  entityType: "Technology";
  label: string;
  category: string;
  status: TechnologyStatus;
  summary: string;
  citationId?: string;
}

export type PersonFlowNode = Node<PersonNodeData, "person">;
export type TechnologyFlowNode = Node<TechnologyNodeData, "technology">;
export type ChronoGraphNode = PersonFlowNode | TechnologyFlowNode;

export type GraphRelationSentiment = "positive" | "negative" | "neutral";

export interface GraphEdgeData extends Record<string, unknown> {
  relation: string;
  dateLabel?: string;
  sentiment?: GraphRelationSentiment;
  summary?: string;
  citationId?: string;
  labelOffsetY?: number;
}

export type ChronoGraphEdge = Edge<GraphEdgeData, "relation">;

export interface GraphDataset {
  id: string;
  title: string;
  subtitle: string;
  nodes: ChronoGraphNode[];
  edges: ChronoGraphEdge[];
}
