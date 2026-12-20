import { SOURCE_BADGE_META } from "@/data/sampleConversation";
import { INDEXED_SOURCE_CHANNELS } from "@/data/samplePrompts";

interface SourcesViewProps {
  onAskSourceQuestion: (question: string) => void;
  onBackToChat: () => void;
}

/**
 * Connected data sources overview accessible from the sidebar navigation.
 */
export function SourcesView({
  onAskSourceQuestion,
  onBackToChat,
}: SourcesViewProps) {
  return (
    <section
      aria-label="Connected Engineering Data Sources"
      className="chat-scrollbar flex min-h-0 flex-1 flex-col gap-5 overflow-y-auto rounded-2xl border border-border bg-surface p-4 shadow-sm sm:p-6"
    >
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border pb-4">
        <div className="min-w-0 flex-1">
          <h2 className="text-lg font-semibold tracking-tight text-foreground">
            Connected Engineering Sources
          </h2>
          <p className="mt-1 text-sm text-muted-foreground">
            ChronoGraph extracts dated triples from Slack threads, GitHub pull
            requests, and Jira tickets with strict provenance links.
          </p>
        </div>

        <button
          type="button"
          onClick={onBackToChat}
          className="cursor-pointer rounded-lg border border-border bg-surface-muted px-3 py-1.5 text-xs font-medium text-foreground transition-colors hover:border-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
        >
          Back to Chat
        </button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {INDEXED_SOURCE_CHANNELS.map((channel) => {
          const meta = SOURCE_BADGE_META[channel.source];

          return (
            <article
              key={channel.id}
              className="flex flex-col justify-between gap-4 rounded-xl border border-border bg-surface-muted/35 p-4"
            >
              <div className="space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${meta.badgeClass}`}
                  >
                    {meta.name}
                  </span>
                  <span className="font-mono text-[11px] font-medium text-success">
                    Indexed
                  </span>
                </div>

                <h3 className="font-mono text-sm font-semibold text-foreground">
                  {channel.name}
                </h3>

                <p className="text-xs leading-5 text-muted-foreground">
                  {channel.summary}
                </p>
              </div>

              <button
                type="button"
                onClick={() => onAskSourceQuestion(channel.sampleQuestion)}
                className="cursor-pointer rounded-lg border border-border bg-surface px-3 py-2.5 text-left text-xs font-medium text-foreground transition-colors hover:border-accent/60 hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
              >
                Ask: &ldquo;{channel.sampleQuestion}&rdquo;
              </button>
            </article>
          );
        })}
      </div>
    </section>
  );
}
