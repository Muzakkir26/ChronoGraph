import { SOURCE_BADGE_META } from "@/data/sampleConversation";
import { GRAPH_NODE_LABELS } from "@/data/samplePrompts";
import type { Citation } from "@/data/types";

interface GraphContextPanelProps {
  selectedCitation: Citation | null;
}

/**
 * Companion side panel displaying the selected citation evidence and graph node schema.
 */
export function GraphContextPanel({
  selectedCitation,
}: GraphContextPanelProps) {
  const sourceMeta = selectedCitation
    ? SOURCE_BADGE_META[selectedCitation.source]
    : null;

  return (
    <aside
      aria-label="Knowledge Graph and Source Evidence"
      className="flex flex-1 flex-col justify-between gap-5 overflow-y-auto rounded-2xl border border-border bg-surface p-5 shadow-sm"
    >
      <div className="space-y-5">
        <div className="flex items-start justify-between gap-3 border-b border-border pb-4">
          <div>
            <h2 className="text-base font-semibold text-foreground">
              Graph &amp; Source Context
            </h2>
            <p className="mt-1 text-xs leading-5 text-muted-foreground">
              Inspect cited source messages alongside the underlying Neo4j
              temporal graph entities.
            </p>
          </div>
          <span className="shrink-0 rounded-md bg-surface-muted px-2.5 py-1 text-xs font-medium text-muted-foreground">
            Knowledge Graph
          </span>
        </div>

        <div className="space-y-2.5">
          <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Highlighted Citation
          </p>
          {selectedCitation && sourceMeta ? (
            <div className="space-y-2.5 rounded-xl border border-border bg-surface-muted/45 p-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span
                  className={`rounded-full border px-2 py-0.5 text-[11px] font-medium ${sourceMeta.badgeClass}`}
                >
                  {selectedCitation.label}
                </span>
                <span className="font-mono text-[11px] text-muted-foreground">
                  {selectedCitation.timestamp}
                </span>
              </div>
              <p className="text-sm leading-relaxed text-foreground">
                &ldquo;{selectedCitation.excerpt}&rdquo;
              </p>
              <div className="flex items-center justify-between border-t border-border/70 pt-2 text-xs text-muted-foreground">
                <span>Author: {selectedCitation.author}</span>
                <span className="font-mono">{selectedCitation.channelOrRepo}</span>
              </div>
            </div>
          ) : (
            <div className="rounded-xl border border-dashed border-border bg-surface-muted/25 p-4 text-xs text-muted-foreground">
              Click any citation pill in the conversation to view the original
              Slack, Jira, or GitHub message.
            </div>
          )}
        </div>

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
      </div>

      <div className="rounded-xl border border-border bg-surface-muted/30 px-3.5 py-2.5 text-xs text-muted-foreground">
        Interactive timeline graph visualization will mount in this panel.
      </div>
    </aside>
  );
}
