/**
 * Top navigation header displaying the ChronoGraph brand, subtitle, and source coverage.
 */
export function AppHeader() {
  return (
    <header className="shrink-0 border-b border-border bg-surface/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div
            aria-hidden="true"
            className="flex h-9 w-9 items-center justify-center rounded-xl bg-accent text-accent-foreground shadow-sm"
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              className="h-5 w-5"
            >
              <circle cx="6" cy="18" r="2.5" />
              <circle cx="12" cy="7" r="2.5" />
              <circle cx="18" cy="15" r="2.5" />
              <path d="M7.6 16.1 10.6 9.1" />
              <path d="M13.7 8.9 16.5 13" />
            </svg>
          </div>
          <div>
            <h1 className="text-base font-semibold tracking-tight text-foreground sm:text-lg">
              ChronoGraph
            </h1>
            <p className="text-xs text-muted-foreground">
              Engineering History Explorer
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <span className="hidden text-xs text-muted-foreground sm:inline">
            Sources: Slack · GitHub · Jira
          </span>
          <span className="rounded-full border border-border bg-surface-muted px-3 py-1 font-mono text-xs font-medium text-foreground">
            Temporal GraphRAG
          </span>
        </div>
      </div>
    </header>
  );
}
