import { DEFAULT_GRAPH_DATASET } from "@/data/graphData";
import { SOURCE_BADGE_META } from "@/data/sampleConversation";
import { GRAPH_NODE_LABELS, GRAPH_RELATIONS } from "@/data/samplePrompts";
import type { Citation, GraphDataset } from "@/data/types";
import { KnowledgeGraphCanvas } from "./KnowledgeGraphCanvas";

interface GraphContextPanelProps {
  selectedCitation: Citation | null;
  graphDataset?: GraphDataset;
  threadCitations?: Citation[];
  onSelectCitation?: (citation: Citation) => void;
  onSelectCitationId?: (citationId: string) => void;
  onExpandGraph?: () => void;
  expanded?: boolean;
  onBackToChat?: () => void;
}

/**
 * Companion panel displaying interactive Knowledge Graph visualization, citation evidence, and schema.
 */
export function GraphContextPanel({
  selectedCitation,
  graphDataset = DEFAULT_GRAPH_DATASET,
  threadCitations = [],
  onSelectCitation,
  onSelectCitationId,
  onExpandGraph,
  expanded = false,
  onBackToChat,
}: GraphContextPanelProps) {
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
            Graph &amp; Source Context
          </h2>
          <p className="mt-1 text-xs leading-5 text-muted-foreground">
            Explore people, technologies, and cited source messages from the
            temporal graph.
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {!expanded && onExpandGraph && (
            <button
              type="button"
              onClick={onExpandGraph}
              className="cursor-pointer rounded-lg border border-border bg-surface-muted px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:border-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              Expand Graph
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
            Knowledge Graph
          </span>
        </div>
      </div>

      <KnowledgeGraphCanvas
        dataset={graphDataset}
        expanded={expanded}
        onSelectCitationId={handleSelectCitationById}
      />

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
