/**
 * Top navigation header for the ChronoGraph web interface.
 */
export function AppHeader() {
  return (
    <header className="border-b border-border bg-surface/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent text-sm font-bold text-accent-foreground shadow-sm">
            CG
          </div>
          <div>
            <h1 className="text-base font-semibold tracking-tight text-foreground">
              ChronoGraph
            </h1>
            <p className="text-xs text-muted-foreground">
              Temporal GraphRAG · Engineering History Explorer
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="rounded-full border border-border bg-surface-muted px-2.5 py-1 font-mono text-xs text-muted-foreground">
            Member-02 · Day 1 Scaffold
          </span>
        </div>
      </div>
    </header>
  );
}
