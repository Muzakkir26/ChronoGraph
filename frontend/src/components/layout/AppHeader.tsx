import type { NavSectionId } from "@/data/types";
import { BrandLogo } from "./BrandLogo";

interface AppHeaderProps {
  activeSection: NavSectionId;
  activeThreadTitle: string;
  isMobileSidebarOpen?: boolean;
  onOpenMobileSidebar: () => void;
  onNewChat: () => void;
}

const SECTION_LABELS: Record<NavSectionId, string> = {
  chat: "Timeline Chat",
  graph: "Knowledge Graph",
  timeline: "Decision Timeline",
  sources: "Data Sources",
};

/**
 * Top workspace header displaying mobile navigation toggle, branding context, and quick actions.
 */
export function AppHeader({
  activeSection,
  activeThreadTitle,
  isMobileSidebarOpen = false,
  onOpenMobileSidebar,
  onNewChat,
}: AppHeaderProps) {
  return (
    <header className="shrink-0 border-b border-border bg-surface/95 backdrop-blur">
      <div className="flex items-center justify-between gap-3 px-4 py-2.5 sm:px-6 sm:py-3">
        <div className="flex min-w-0 items-center gap-2.5 sm:gap-3">
          <button
            type="button"
            onClick={onOpenMobileSidebar}
            aria-label="Open navigation sidebar"
            aria-expanded={isMobileSidebarOpen}
            aria-controls="primary-sidebar"
            className="flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-xl border border-border bg-surface-muted/70 text-foreground transition-colors hover:border-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent lg:hidden"
          >
            <svg
              aria-hidden="true"
              viewBox="0 0 20 20"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.75"
              className="h-4 w-4"
            >
              <path
                strokeLinecap="round"
                d="M3.5 5.5h13M3.5 10h13M3.5 14.5h13"
              />
            </svg>
          </button>

          <div
            aria-hidden="true"
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-accent text-accent-foreground shadow-sm lg:hidden"
          >
            <BrandLogo />
          </div>

          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h1 className="text-base font-semibold tracking-tight text-foreground lg:hidden">
                ChronoGraph
              </h1>
              <span className="hidden text-sm font-semibold tracking-tight text-foreground lg:inline">
                {SECTION_LABELS[activeSection]}
              </span>
              {activeSection === "chat" && (
                <>
                  <span className="hidden text-xs text-muted-foreground lg:inline">
                    /
                  </span>
                  <span className="hidden truncate text-xs text-muted-foreground lg:inline">
                    {activeThreadTitle}
                  </span>
                </>
              )}
            </div>
            <p className="truncate text-xs text-muted-foreground lg:hidden">
              Engineering History Explorer
            </p>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          <span className="hidden text-xs text-muted-foreground md:inline">
            Slack · GitHub · Jira
          </span>
          <button
            type="button"
            onClick={onNewChat}
            className="cursor-pointer rounded-lg border border-border bg-surface-muted px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:border-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent lg:hidden"
          >
            New Chat
          </button>
          <span className="hidden rounded-full border border-border bg-surface-muted px-3 py-1 font-mono text-xs font-medium text-foreground sm:inline-flex">
            Temporal GraphRAG
          </span>
        </div>
      </div>
    </header>
  );
}
