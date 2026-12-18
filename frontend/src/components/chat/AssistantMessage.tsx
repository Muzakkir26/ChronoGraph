"use client";

import { useEffect, useState, type ReactNode } from "react";
import { BrandLogo } from "@/components/layout/BrandLogo";
import { SOURCE_BADGE_META } from "@/data/sampleConversation";
import type { ChatMessage, Citation } from "@/data/types";

interface AssistantMessageProps {
  message: ChatMessage;
  selectedCitationId: string | null;
  onSelectCitation: (citation: Citation) => void;
}

interface AssistantFrameProps {
  metaLabel: string;
  action?: ReactNode;
  children: ReactNode;
}

function formatMessageForClipboard(message: ChatMessage): string {
  const lines: string[] = [];
  if (message.timeline && message.timeline.length > 0) {
    for (const item of message.timeline) {
      lines.push(`${item.date}: ${item.summary}`);
    }
    lines.push("");
  }
  lines.push(message.content);
  if (message.citations && message.citations.length > 0) {
    lines.push("");
    lines.push(
      `Sources: ${message.citations.map((citation) => citation.label).join(", ")}`,
    );
  }
  return lines.join("\n");
}

function AssistantFrame({ metaLabel, action, children }: AssistantFrameProps) {
  return (
    <article
      aria-label="ChronoGraph assistant message"
      className="flex items-start gap-3"
    >
      <div
        aria-hidden="true"
        className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border bg-surface-muted text-accent"
      >
        <BrandLogo className="h-4 w-4" />
      </div>

      <div className="min-w-0 flex-1 space-y-1.5">
        <div className="flex items-center justify-between gap-2 text-xs text-muted-foreground">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-foreground">ChronoGraph</span>
            <span>·</span>
            <span>{metaLabel}</span>
          </div>
          {action}
        </div>

        <div className="space-y-4 rounded-2xl rounded-tl-sm border border-border bg-surface-muted/45 p-4 text-sm leading-relaxed text-foreground sm:p-5">
          {children}
        </div>
      </div>
    </article>
  );
}

/**
 * Renders a ChronoGraph assistant response with dated timeline milestones and clickable citations.
 */
export function AssistantMessage({
  message,
  selectedCitationId,
  onSelectCitation,
}: AssistantMessageProps) {
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!copied) return;
    const timer = window.setTimeout(() => setCopied(false), 2000);
    return () => window.clearTimeout(timer);
  }, [copied]);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(formatMessageForClipboard(message));
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  const citationMap = new Map(
    (message.citations ?? []).map((citation) => [citation.id, citation]),
  );

  return (
    <AssistantFrame
      metaLabel={message.createdAt}
      action={
        <button
          type="button"
          onClick={handleCopy}
          aria-label="Copy assistant response"
          className="cursor-pointer rounded-md border border-transparent px-2 py-0.5 text-[11px] font-medium text-muted-foreground transition-colors hover:border-border hover:bg-surface-muted hover:text-foreground"
        >
          {copied ? "Copied" : "Copy"}
        </button>
      }
    >
      {message.timeline && message.timeline.length > 0 && (
        <ol className="space-y-2.5 border-l-2 border-accent/30 pl-3.5">
          {message.timeline.map((item) => {
            const linkedCitation = item.citationId
              ? citationMap.get(item.citationId)
              : undefined;

            return (
              <li key={`${item.date}-${item.summary}`} className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded bg-accent-soft px-2 py-0.5 font-mono text-xs font-semibold text-accent">
                    {item.date}
                  </span>
                  {linkedCitation && (
                    <button
                      type="button"
                      onClick={() => onSelectCitation(linkedCitation)}
                      className={`cursor-pointer rounded-full border px-2 py-0.5 text-[11px] font-medium transition-opacity hover:opacity-85 ${SOURCE_BADGE_META[linkedCitation.source].badgeClass}`}
                    >
                      {linkedCitation.label}
                    </button>
                  )}
                </div>
                <p className="text-sm text-foreground">{item.summary}</p>
              </li>
            );
          })}
        </ol>
      )}

      <p className="whitespace-pre-wrap break-words text-sm leading-6 text-foreground">
        {message.content}
      </p>

      {message.citations && message.citations.length > 0 && (
        <div className="border-t border-border/80 pt-3">
          <p className="mb-2 text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
            Citations
          </p>
          <div className="flex flex-wrap gap-2">
            {message.citations.map((citation) => {
              const isSelected = selectedCitationId === citation.id;
              const meta = SOURCE_BADGE_META[citation.source];

              return (
                <button
                  key={citation.id}
                  type="button"
                  onClick={() => onSelectCitation(citation)}
                  className={`cursor-pointer rounded-full border px-2.5 py-1 text-xs font-medium transition-all ${meta.badgeClass} ${
                    isSelected
                      ? "ring-2 ring-accent ring-offset-1 ring-offset-surface"
                      : "hover:opacity-85"
                  }`}
                >
                  {citation.label}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </AssistantFrame>
  );
}

/**
 * Displays an inline thinking indicator while ChronoGraph prepares a response.
 */
export function AssistantTypingBubble() {
  return (
    <AssistantFrame metaLabel="Searching graph...">
      <div
        role="status"
        aria-live="polite"
        className="flex items-center gap-2.5 text-sm text-muted-foreground"
      >
        <span className="flex items-center gap-1" aria-hidden="true">
          <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-accent [animation-delay:-0.2s]" />
          <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-accent [animation-delay:-0.1s]" />
          <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-accent" />
        </span>
        <span>Querying temporal graph &amp; citations...</span>
      </div>
    </AssistantFrame>
  );
}
