import { GRAPH_NODE_LABELS } from "@/data/samplePrompts";

/**
 * Side panel reserved for the interactive Neo4j graph/timeline view (Week 2)
 * and source message citation drawer (Week 3).
 */
export function GraphPanelPlaceholder() {
  return (
    <aside
      aria-label="Knowledge Graph and Citations"
      className="flex flex-1 flex-col justify-between rounded-2xl border border-border bg-surface p-5 shadow-sm"
    >
      <div className="space-y-5">
        <div className="flex items-start justify-between gap-4 border-b border-border pb-4">
          <div>
            <h2 className="text-lg font-semibold text-foreground">
              Graph &amp; Citations
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Interactive timeline graph (React Flow / vis.js) and clickable
              original message citations.
            </p>
          </div>
          <span className="shrink-0 rounded-md bg-surface-muted px-2.5 py-1 text-xs font-medium text-muted-foreground">
            Week 2–3
          </span>
        </div>

        <div className="space-y-2.5">
          <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Schema Node Types
          </p>
          <ul className="space-y-2">
            {GRAPH_NODE_LABELS.map((node) => (
              <li
                key={node.label}
                className="flex items-baseline justify-between gap-3 rounded-lg border border-border bg-surface-muted/40 px-3 py-2"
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

      <div className="mt-6 rounded-xl border border-dashed border-border bg-surface-muted/30 p-4 text-center">
        <p className="text-xs text-muted-foreground">
          Organized structure ready under <code className="font-mono">src/components</code>,{" "}
          <code className="font-mono">src/styles</code>, and{" "}
          <code className="font-mono">src/data</code>.
        </p>
      </div>
    </aside>
  );
}
