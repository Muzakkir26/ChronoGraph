"use client";

import { useState } from "react";
import { DecisionTimeline } from "@/components/timeline/DecisionTimeline";
import { DEFAULT_GRAPH_DATASET } from "@/data/graphData";
import { SOURCE_BADGE_META } from "@/data/sampleConversation";
import { GRAPH_NODE_LABELS, GRAPH_RELATIONS } from "@/data/samplePrompts";
import { DEFAULT_TIMELINE_DATASET } from "@/data/timelineData";
import type { Citation, GraphDataset, TimelineDataset } from "@/data/types";
import { KnowledgeGraphCanvas } from "./KnowledgeGraphCanvas";

type ContextTab = "graph" | "timeline";

interface GraphContextPanelProps {
  selectedCitation: Citation | null;
  graphDataset?: GraphDataset;
  timelineDataset?: TimelineDataset;
  threadCitations?: Citation[];
  onSelectCitation?: (citation: Citation) => void;
  onSelectCitationId?: (citationId: string) => void;
  onExpandGraph?: () => void;
  onExpandTimeline?: () => void;
  expanded?: boolean;
  initialTab?: ContextTab;
  onBackToChat?: () => void;
}

/**
 * Companion panel displaying interactive Knowledge Graph, Decision Timeline, citation evidence, and schema.
 */
export function GraphContextPanel({
  selectedCitation,
  graphDataset = DEFAULT_GRAPH_DATASET,
  timelineDataset = DEFAULT_TIMELINE_DATASET,
  threadCitations = [],
  onSelectCitation,
  onSelectCitationId,
  onExpandGraph,
  onExpandTimeline,
  expanded = false,
  initialTab = "graph",
  onBackToChat,
}: GraphContextPanelProps) {
  const [activeTab, setActiveTab] = useState<ContextTab>(initialTab);
  const currentTab = expanded ? initialTab : activeTab;

  const sourceMeta = selectedCitation
    ? SOURCE_BADGE_META[selectedCitation.source]
    : null;

  function handleSelectCitationById(citationId: string) {
    if (onSelectCitationId) {
      onSelectCitationId(citationId);
      return;
    }
    if (onSelectCitation) {
      const matched = threadCitations.find(
        (citation) => citation.id === citationId,
      );
      if (matched) {
        onSelectCitation(matched);
      }
    }
  }

  return (
    <aside
      aria-label="Knowledge Graph and Source Evidence"
      className="chat-scrollbar flex min-h-0 flex-1 flex-col gap-5 overflow-y-auto rounded-2xl border border-border bg-surface p-4 shadow-sm sm:p-5"
    >
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border pb-4">
        <div className="min-w-0 flex-1">
          <h2 className="text-base font-semibold tracking-tight text-foreground">
            {currentTab === "timeline"
              ? "Decision Timeline & Evidence"
              : "Graph & Source Context"}
          </h2>
          <p className="mt-1 text-xs leading-5 text-muted-foreground">
            {currentTab === "timeline"
              ? "Trace engineering decisions chronologically across people, technologies, and citations."
              : "Explore people, technologies, directional relationships, and cited source messages."}
          </p>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          {!expanded && currentTab === "graph" && onExpandGraph && (
            <button
              type="button"
              onClick={onExpandGraph}
              className="cursor-pointer rounded-lg border border-border bg-surface-muted px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:border-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              Expand Graph
            </button>
          )}
          {!expanded && currentTab === "timeline" && onExpandTimeline && (
            <button
              type="button"
              onClick={onExpandTimeline}
              className="cursor-pointer rounded-lg border border-border bg-surface-muted px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:border-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              Expand Timeline
            </button>
          )}
          {expanded && onBackToChat && (
            <button
              type="button"
              onClick={onBackToChat}
              className="cursor-pointer rounded-lg border border-border bg-surface-muted px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:border-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              Back to Chat
            </button>
          )}
          <span className="rounded-md bg-surface-muted px-2.5 py-1 text-xs font-medium text-muted-foreground">
            {currentTab === "timeline" ? "Timeline" : "Knowledge Graph"}
          </span>
        </div>
      </div>

      {!expanded && (
        <div
          role="tablist"
          aria-label="Context view mode"
          className="grid grid-cols-2 gap-1 rounded-xl border border-border bg-surface-muted/60 p-1"
        >
          <button
            type="button"
            role="tab"
            aria-selected={currentTab === "graph"}
            onClick={() => setActiveTab("graph")}
            className={`cursor-pointer rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
              currentTab === "graph"
                ? "bg-surface text-foreground shadow-2xs"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Graph
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={currentTab === "timeline"}
            onClick={() => setActiveTab("timeline")}
            className={`cursor-pointer rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
              currentTab === "timeline"
                ? "bg-surface text-foreground shadow-2xs"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Timeline
          </button>
        </div>
      )}

      {currentTab === "graph" ? (
        <KnowledgeGraphCanvas
          dataset={graphDataset}
          expanded={expanded}
          onSelectCitationId={handleSelectCitationById}
          highlightedNodeId={
            selectedCitation
              ? (graphDataset.nodes.find(
                  (node) => node.data.citationId === selectedCitation.id,
                )?.id ?? null)
              : null
          }
        />
      ) : (
        <DecisionTimeline
          dataset={timelineDataset}
          selectedCitationId={selectedCitation?.id ?? null}
          onSelectCitationId={handleSelectCitationById}
          expanded={expanded}
        />
      )}

      <div className="space-y-2.5">
        <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
          Highlighted Citation
        </p>
        {selectedCitation && sourceMeta ? (
          <div className="space-y-2.5 rounded-xl border border-border bg-surface-muted/45 p-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span
                className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${sourceMeta.badgeClass}`}
              >
                {selectedCitation.label}
              </span>
              <span className="font-mono text-[11px] tabular-nums text-muted-foreground">
                {selectedCitation.timestamp}
              </span>
            </div>
            <p className="text-sm leading-relaxed text-foreground">
              &ldquo;{selectedCitation.excerpt}&rdquo;
            </p>
            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border/70 pt-2 text-xs text-muted-foreground">
              <span>Author: {selectedCitation.author}</span>
              <span className="font-mono">{selectedCitation.channelOrRepo}</span>
            </div>
          </div>
        ) : (
          <div className="rounded-xl border border-dashed border-border bg-surface-muted/25 p-4 text-xs leading-5 text-muted-foreground">
            Click any citation pill in the conversation to view the original
            Slack, Jira, or GitHub message.
          </div>
        )}
      </div>

      {expanded && threadCitations.length > 0 && onSelectCitation && (
        <div className="space-y-2.5">
          <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Active Conversation Citations
          </p>
          <div className="flex flex-wrap gap-2">
            {threadCitations.map((citation) => {
              const isSelected = selectedCitation?.id === citation.id;
              const badge = SOURCE_BADGE_META[citation.source].badgeClass;

              return (
                <button
                  key={citation.id}
                  type="button"
                  onClick={() => onSelectCitation(citation)}
                  className={`cursor-pointer rounded-full border px-3 py-1 text-xs font-medium transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${badge} ${
                    isSelected
                      ? "ring-2 ring-accent ring-offset-1 ring-offset-surface"
                      : "hover:opacity-85"
                  }`}
                >
                  {citation.label}
                </button>
              );
            })}
          </div>
        </div>
      )}

      <div className={expanded ? "grid gap-5 md:grid-cols-2" : "space-y-5"}>
        <div className="space-y-2.5">
          <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Graph Entity Model
          </p>
          <ul className="space-y-2">
            {GRAPH_NODE_LABELS.map((node) => (
              <li
                key={node.label}
                className="flex items-baseline justify-between gap-3 rounded-lg border border-border bg-surface-muted/35 px-3 py-2"
              >
                <span className="font-mono text-xs font-semibold text-accent">
                  :{node.label}
                </span>
                <span className="text-right text-xs text-muted-foreground">
                  {node.description}
                </span>
              </li>
            ))}
          </ul>
        </div>

        {expanded && (
          <div className="space-y-2.5">
            <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
              Temporal Relationships
            </p>
            <ul className="space-y-2">
              {GRAPH_RELATIONS.map((rel) => (
                <li
                  key={rel.type}
                  className="flex items-baseline justify-between gap-3 rounded-lg border border-border bg-surface-muted/35 px-3 py-2"
                >
                  <span className="font-mono text-xs font-semibold text-foreground">
                    {rel.type}
                  </span>
                  <span className="text-right font-mono text-[11px] text-muted-foreground">
                    {rel.pattern}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </aside>
  );
}
