import { STARTER_PROMPTS } from "@/data/samplePrompts";

/**
 * Starter chat panel layout for the ChronoGraph chat interface.
 */
export function ChatWorkspacePlaceholder() {
  return (
    <section
      aria-label="Timeline Chat Workspace"
      className="flex flex-1 flex-col justify-between rounded-2xl border border-border bg-surface p-5 shadow-sm"
    >
      <div className="space-y-5">
        <div className="flex items-start justify-between gap-4 border-b border-border pb-4">
          <div>
            <h2 className="text-lg font-semibold text-foreground">
              Ask Engineering History
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Query dated decisions across Slack, GitHub PRs, and Jira with
              chronological answers and source citations.
            </p>
          </div>
          <span className="shrink-0 rounded-md bg-surface-muted px-2.5 py-1 text-xs font-medium text-muted-foreground">
            Timeline Chat
          </span>
        </div>

        <div className="space-y-3">
          <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Example Timeline Questions
          </p>
          <div className="grid gap-3">
            {STARTER_PROMPTS.map((prompt) => (
              <div
                key={prompt.id}
                className="rounded-xl border border-border bg-surface-muted/60 p-3.5 transition-colors hover:border-accent/50"
              >
                <div className="flex items-center justify-between gap-2 text-xs text-muted-foreground">
                  <span className="font-medium text-accent">{prompt.topic}</span>
                  <span className="font-mono">{prompt.timeframe}</span>
                </div>
                <p className="mt-1.5 text-sm font-medium text-foreground">
                  {prompt.question}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="mt-6 border-t border-border pt-4">
        <div className="flex items-center justify-between gap-3 rounded-xl border border-border bg-background px-3.5 py-2.5">
          <span className="text-sm text-muted-foreground">
            Chat composer ready to connect to the FastAPI `/query` endpoint...
          </span>
          <span className="rounded-lg bg-accent px-3 py-1.5 text-xs font-semibold text-accent-foreground opacity-75">
            Ask
          </span>
        </div>
      </div>
    </section>
  );
}
