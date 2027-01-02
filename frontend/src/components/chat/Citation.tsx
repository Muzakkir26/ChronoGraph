"use client";

import { formatCitationDate } from "@/data/sampleCitations";
import { SOURCE_BADGE_META } from "@/data/sampleConversation";
import type { Citation as CitationData, MessageSource } from "@/data/types";

export type CitationVariant = "pill" | "card";
export type CitationSize = "sm" | "md";

interface CitationProps {
  citation: CitationData;
  isSelected?: boolean;
  onSelect?: (citation: CitationData) => void;
  variant?: CitationVariant;
  size?: CitationSize;
  showSourceType?: boolean;
  showDate?: boolean;
  showReference?: boolean;
  showMessageId?: boolean;
  className?: string;
}

function SourceIcon({ source }: { source: MessageSource }) {
  if (source === "slack") {
    return (
      <svg
        aria-hidden="true"
        viewBox="0 0 16 16"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        className="h-3 w-3 shrink-0"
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
        className="h-3 w-3 shrink-0"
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
      className="h-3 w-3 shrink-0"
    >
      <circle cx="4.5" cy="4" r="1.5" />
      <circle cx="4.5" cy="12" r="1.5" />
      <circle cx="11.5" cy="6.5" r="1.5" />
      <path d="M4.5 5.5v5M11.5 8v1.5a2 2 0 0 1-2 2h-3.5" />
    </svg>
  );
}

/**
 * Reusable citation component supporting compact clickable pills and detailed source evidence cards.
 */
export function Citation({
  citation,
  isSelected = false,
  onSelect,
  variant = "pill",
  size = "md",
  showSourceType = false,
  showDate = false,
  showReference = false,
  showMessageId = false,
  className = "",
}: CitationProps) {
  const sourceMeta = SOURCE_BADGE_META[citation.source];
  const dateLabel = formatCitationDate(citation.timestamp);
  const tooltipText = `${sourceMeta.name} · ${citation.channelOrRepo} · ${dateLabel} · ID: ${citation.id}`;

  if (variant === "card") {
    return (
      <article
        aria-label={`Citation details for ${citation.label}`}
        data-testid={`citation-card-${citation.id}`}
        data-source={citation.source}
        className={`space-y-2.5 rounded-xl border border-border bg-surface-muted/45 p-3.5 ${className}`}
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <span
              className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${sourceMeta.badgeClass}`}
            >
              <SourceIcon source={citation.source} />
              {citation.label}
            </span>
            <span className="text-[11px] font-medium text-muted-foreground">
              {sourceMeta.name}
            </span>
          </div>
          <span className="font-mono text-[11px] tabular-nums text-muted-foreground">
            {citation.timestamp}
          </span>
        </div>

        <p className="text-sm leading-relaxed text-foreground">
          &ldquo;{citation.excerpt}&rdquo;
        </p>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border/70 pt-2 text-xs text-muted-foreground">
          <span>Author: {citation.author}</span>
          <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
            <span>{citation.channelOrRepo}</span>
            {showMessageId && (
              <span
                title={`Message ID: ${citation.id}`}
                className="rounded border border-border bg-surface px-1.5 py-0.5 text-[10px] text-muted-foreground"
              >
                {citation.id}
              </span>
            )}
          </div>
        </div>
      </article>
    );
  }

  const isRichRow = showSourceType || showReference;
  const sizeClass =
    size === "sm"
      ? "px-2 py-0.5 text-[11px]"
      : isRichRow
        ? "rounded-xl px-3 py-2 text-left text-xs"
        : "px-2.5 py-1 text-xs";
  const shapeClass = isRichRow ? "rounded-xl" : "rounded-full";
  const selectedClass = isSelected
    ? isRichRow
      ? "border-accent ring-2 ring-accent ring-offset-1 ring-offset-surface shadow-xs"
      : "ring-2 ring-accent ring-offset-1 ring-offset-surface shadow-xs"
    : "hover:opacity-90 hover:shadow-2xs";

  const content = isRichRow ? (
    <span className="flex flex-col gap-0.5">
      <span className="flex flex-wrap items-center gap-1.5">
        <SourceIcon source={citation.source} />
        {showSourceType && (
          <span className="rounded bg-background/70 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide">
            {sourceMeta.name}
          </span>
        )}
        <span className="font-semibold">{citation.label}</span>
        {isSelected && (
          <span className="rounded-full bg-accent px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wide text-accent-foreground">
            Selected
          </span>
        )}
      </span>
      {(showReference || showDate || showMessageId) && (
        <span className="flex flex-wrap items-center gap-x-2 gap-y-0.5 font-mono text-[10px] tabular-nums opacity-80">
          {showReference && <span>{citation.channelOrRepo}</span>}
          {showDate && <span>{dateLabel}</span>}
          {showMessageId && <span>{citation.id}</span>}
        </span>
      )}
    </span>
  ) : (
    <>
      <span>{citation.label}</span>
      {showDate && (
        <span className="ml-1.5 font-mono text-[10px] tabular-nums opacity-75">
          {dateLabel}
        </span>
      )}
      {showMessageId && (
        <span className="ml-1.5 rounded bg-background/60 px-1 font-mono text-[10px] opacity-80">
          {citation.id}
        </span>
      )}
    </>
  );

  if (onSelect) {
    return (
      <button
        type="button"
        onClick={() => onSelect(citation)}
        aria-pressed={isSelected}
        title={tooltipText}
        data-testid={`citation-${citation.id}`}
        data-source={citation.source}
        data-selected={isSelected ? "true" : "false"}
        className={`inline-flex cursor-pointer items-center border font-medium transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${shapeClass} ${sizeClass} ${sourceMeta.badgeClass} ${selectedClass} ${className}`}
      >
        {content}
      </button>
    );
  }

  return (
    <span
      title={tooltipText}
      data-testid={`citation-${citation.id}`}
      data-source={citation.source}
      className={`inline-flex items-center border font-medium ${shapeClass} ${sizeClass} ${sourceMeta.badgeClass} ${className}`}
    >
      {content}
    </span>
  );
}
