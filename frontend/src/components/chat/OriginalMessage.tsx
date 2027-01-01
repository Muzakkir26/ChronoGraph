"use client";

import { formatCitationDate } from "@/data/sampleCitations";
import { SOURCE_BADGE_META } from "@/data/sampleConversation";
import type { Citation, MessageSource } from "@/data/types";

interface OriginalMessageProps {
  citation: Citation | null;
  onClose?: () => void;
  currentIndex?: number;
  totalCount?: number;
  onPrev?: () => void;
  onNext?: () => void;
}

const SOURCE_ACCENT_BORDER: Record<MessageSource, string> = {
  slack: "border-l-sky-500",
  jira: "border-l-amber-500",
  github: "border-l-emerald-500",
};

const SOURCE_AVATAR_STYLE: Record<MessageSource, string> = {
  slack: "bg-sky-500/15 text-sky-700 dark:text-sky-300 border-sky-500/30",
  jira: "bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30",
  github:
    "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30",
};

function getInitials(name: string): string {
  const trimmed = name.trim();
  if (!trimmed) return "?";
  const parts = trimmed
    .split(/[_\s-]+/)
    .map((part) => part.trim())
    .filter(Boolean);

  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
  }
  return trimmed.slice(0, 2).toUpperCase();
}

function PlatformIcon({ source }: { source: MessageSource }) {
  if (source === "slack") {
    return (
      <svg
        aria-hidden="true"
        viewBox="0 0 16 16"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        className="h-3.5 w-3.5 shrink-0"
      >
        <path d="M5.5 2.5v11M10.5 2.5v11M2.5 5.5h11M2.5 10.5h11" />
      </svg>
    );
  }

  if (source === "jira") {
    return (
      <svg
        aria-hidden="true"
        viewBox="0 0 16 16"
        fill="currentColor"
        className="h-3.5 w-3.5 shrink-0"
      >
        <path d="M8 1.5 14.5 8 8 14.5 1.5 8 8 1.5Zm0 2.9L4.4 8 8 11.6 11.6 8 8 4.4Z" />
      </svg>
    );
  }

  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 16 16"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="h-3.5 w-3.5 shrink-0"
    >
      <circle cx="4.5" cy="4" r="1.5" />
      <circle cx="4.5" cy="12" r="1.5" />
      <circle cx="11.5" cy="6.5" r="1.5" />
      <path d="M4.5 5.5v5M11.5 8v1.5a2 2 0 0 1-2 2h-3.5" />
    </svg>
  );
}

/**
 * Displays the original Slack, Jira, or GitHub source message for a selected citation.
 */
export function OriginalMessage({
  citation,
  onClose,
  currentIndex,
  totalCount,
  onPrev,
  onNext,
}: OriginalMessageProps) {
  if (!citation) {
    return (
      <div
        data-testid="original-message-empty"
        className="rounded-xl border border-dashed border-border bg-surface-muted/25 p-4 text-xs leading-5 text-muted-foreground"
      >
        Click any citation pill in the conversation to view the original Slack,
        Jira, or GitHub message.
      </div>
    );
  }

  const sourceMeta = SOURCE_BADGE_META[citation.source];
  const dateLabel = formatCitationDate(citation.timestamp || "Unknown date");
  const senderName = citation.author.trim() || "Unknown sender";
  const messageText =
    citation.excerpt.trim() || "Original message text is unavailable.";
  const referenceLabel = citation.channelOrRepo.trim() || "Unspecified source";
  const messageId = citation.id.trim() || "unknown-id";
  const showNavigation =
    typeof totalCount === "number" &&
    totalCount > 1 &&
    typeof currentIndex === "number" &&
    currentIndex >= 0 &&
    Boolean(onPrev || onNext);

  return (
    <article
      aria-label={`Original ${sourceMeta.name} message`}
      data-testid="original-message"
      data-source={citation.source}
      data-citation-id={citation.id}
      className={`overflow-hidden rounded-xl border border-l-4 border-border bg-surface-muted/45 shadow-2xs ${SOURCE_ACCENT_BORDER[citation.source]}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border/70 bg-surface/80 px-3.5 py-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${sourceMeta.badgeClass}`}
          >
            <PlatformIcon source={citation.source} />
            {sourceMeta.name}
          </span>
          <span className="font-mono text-[11px] font-medium text-foreground">
            {referenceLabel}
          </span>
        </div>

        <div className="flex items-center gap-2">
          <time
            dateTime={dateLabel}
            title={citation.timestamp}
            className="rounded bg-surface-muted px-1.5 py-0.5 font-mono text-[11px] tabular-nums text-muted-foreground"
          >
            {dateLabel}
          </time>
          {onClose && (
            <button
              type="button"
              onClick={onClose}
              aria-label="Close original message panel"
              className="inline-flex cursor-pointer items-center gap-1 rounded-md border border-border bg-surface px-2 py-0.5 text-[10px] font-medium text-muted-foreground transition-colors hover:border-danger-border hover:bg-danger-soft hover:text-danger focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              <span aria-hidden="true">×</span>
              <span>Close</span>
            </button>
          )}
        </div>
      </div>

      {showNavigation && (
        <div
          aria-label="Citation navigation controls"
          className="flex items-center justify-between gap-2 border-b border-border/60 bg-surface-muted/50 px-3.5 py-1.5 text-[11px]"
        >
          <span className="font-mono tabular-nums text-muted-foreground">
            Citation {currentIndex + 1} of {totalCount}
          </span>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={onPrev}
              aria-label="Previous citation"
              className="cursor-pointer rounded-md border border-border bg-surface px-2 py-0.5 font-medium text-foreground transition-colors hover:border-accent/50 hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              ← Prev
            </button>
            <button
              type="button"
              onClick={onNext}
              aria-label="Next citation"
              className="cursor-pointer rounded-md border border-border bg-surface px-2 py-0.5 font-medium text-foreground transition-colors hover:border-accent/50 hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              Next →
            </button>
          </div>
        </div>
      )}

      <div className="space-y-3 p-3.5">
        <div className="flex items-center gap-2.5">
          <div
            aria-hidden="true"
            className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full border text-[11px] font-bold ${SOURCE_AVATAR_STYLE[citation.source]}`}
          >
            {getInitials(senderName)}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-xs font-semibold text-foreground">
              Author: {senderName}
            </p>
            <p className="truncate font-mono text-[10px] tabular-nums text-muted-foreground">
              {citation.timestamp || "Date unavailable"}
            </p>
          </div>
        </div>

        <blockquote className="rounded-lg border border-border/70 bg-surface px-3 py-2.5 text-sm leading-relaxed text-foreground">
          &ldquo;{messageText}&rdquo;
        </blockquote>

        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-muted-foreground">
          <span>Source reference: {citation.label}</span>
          <span
            title={`Message ID: ${messageId}`}
            className="rounded border border-border bg-surface px-1.5 py-0.5 font-mono text-[10px]"
          >
            {messageId}
          </span>
        </div>
      </div>
    </article>
  );
}
