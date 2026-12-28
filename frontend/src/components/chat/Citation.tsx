"use client";

import { formatCitationDate } from "@/data/sampleCitations";
import { SOURCE_BADGE_META } from "@/data/sampleConversation";
import type { Citation as CitationData } from "@/data/types";

export type CitationVariant = "pill" | "card";
export type CitationSize = "sm" | "md";

interface CitationProps {
  citation: CitationData;
  isSelected?: boolean;
  onSelect?: (citation: CitationData) => void;
  variant?: CitationVariant;
  size?: CitationSize;
  showDate?: boolean;
  showMessageId?: boolean;
  className?: string;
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
  showDate = false,
  showMessageId = false,
  className = "",
}: CitationProps) {
  const sourceMeta = SOURCE_BADGE_META[citation.source];
  const dateLabel = formatCitationDate(citation.timestamp);
  const tooltipText = `${sourceMeta.name} · ${dateLabel} · ID: ${citation.id}`;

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
              className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${sourceMeta.badgeClass}`}
            >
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

  const sizeClass =
    size === "sm" ? "px-2 py-0.5 text-[11px]" : "px-2.5 py-1 text-xs";
  const selectedClass = isSelected
    ? "ring-2 ring-accent ring-offset-1 ring-offset-surface"
    : "hover:opacity-85";

  const content = (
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
        className={`inline-flex cursor-pointer items-center rounded-full border font-medium transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${sizeClass} ${sourceMeta.badgeClass} ${selectedClass} ${className}`}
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
      className={`inline-flex items-center rounded-full border font-medium ${sizeClass} ${sourceMeta.badgeClass} ${className}`}
    >
      {content}
    </span>
  );
}
