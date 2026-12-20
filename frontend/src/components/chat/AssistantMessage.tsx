"use client";

import type { ReactNode } from "react";
import { BrandLogo } from "@/components/layout/BrandLogo";
import { SOURCE_BADGE_META } from "@/data/sampleConversation";
import type { ChatMessage, Citation } from "@/data/types";
import { useCopyFeedback } from "./useCopyFeedback";

interface AssistantMessageProps {
  message: ChatMessage;
  selectedCitationId: string | null;
  onSelectCitation: (citation: Citation) => void;
  isLatest?: boolean;
  isResponding?: boolean;
  onFollowUp?: (question: string) => void;
}

interface AssistantFrameProps {
  metaLabel: string;
  isoTimestamp?: string;
  isMock?: boolean;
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
  if (message.highlights && message.highlights.length > 0) {
    lines.push("");
    lines.push(`Key takeaways: ${message.highlights.join("; ")}`);
  }
  if (message.citations && message.citations.length > 0) {
    lines.push("");
    lines.push(
      `Sources: ${message.citations.map((citation) => citation.label).join(", ")}`,
    );
  }
  return lines.join("\n");
}

function AssistantFrame({
  metaLabel,
  isoTimestamp,
  isMock = false,
  action,
  children,
}: AssistantFrameProps) {
  return (
    <article
      aria-label="ChronoGraph assistant message"
      className="flex items-start gap-2.5 sm:gap-3"
    >
      <div
        aria-hidden="true"
        className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border bg-surface-elevated text-accent shadow-2xs"
      >
        <BrandLogo className="h-4 w-4" />
      </div>

      <div className="min-w-0 flex-1 space-y-1.5">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-foreground">ChronoGraph</span>
            {isMock && (
              <span
                title="Temporary mock response until backend API is connected"
                className="rounded-full border border-border bg-surface-muted px-2 py-0.5 text-[10px] font-medium text-muted-foreground"
              >
                Mock Response
              </span>
            )}
            <span aria-hidden="true">·</span>
            <time
              dateTime={isoTimestamp}
              title={isoTimestamp ?? metaLabel}
              className="font-mono text-[11px] tabular-nums"
            >
              {metaLabel}
            </time>
          </div>
          {action}
        </div>

        <div className="space-y-4 rounded-2xl rounded-tl-xs border border-border bg-surface-elevated p-4 text-sm leading-relaxed text-foreground shadow-2xs sm:p-5">
          {children}
        </div>
      </div>
    </article>
  );
}

/**
 * Renders a ChronoGraph assistant response with dated timeline milestones, takeaways, and citations.
 */
export function AssistantMessage({
  message,
  selectedCitationId,
  onSelectCitation,
  isLatest = false,
  isResponding = false,
  onFollowUp,
}: AssistantMessageProps) {
  const { copied, copyText } = useCopyFeedback();

  const citationMap = new Map(
    (message.citations ?? []).map((citation) => [citation.id, citation]),
  );

  return (
    <AssistantFrame
      metaLabel={message.createdAt}
      isoTimestamp={message.isoTimestamp}
      isMock={message.isMock}
      action={
        <button
          type="button"
          onClick={() => copyText(formatMessageForClipboard(message))}
          aria-label="Copy assistant response"
          className="cursor-pointer rounded-md border border-transparent px-2 py-0.5 text-[11px] font-medium text-muted-foreground transition-colors hover:border-border hover:bg-surface-muted hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
        >
          {copied ? "Copied" : "Copy"}
        </button>
      }
    >
      {message.timeline && message.timeline.length > 0 && (
        <ol className="space-y-3 border-l-2 border-accent/30 pl-3.5">
          {message.timeline.map((item) => {
            const linkedCitation = item.citationId
              ? citationMap.get(item.citationId)
              : undefined;

            return (
              <li key={`${item.date}-${item.summary}`} className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded bg-accent-soft px-2 py-0.5 font-mono text-xs font-semibold tabular-nums text-accent">
                    {item.date}
                  </span>
                  {linkedCitation && (
                    <button
                      type="button"
                      onClick={() => onSelectCitation(linkedCitation)}
                      className={`cursor-pointer rounded-full border px-2 py-0.5 text-[11px] font-medium transition-opacity hover:opacity-85 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${SOURCE_BADGE_META[linkedCitation.source].badgeClass}`}
                    >
                      {linkedCitation.label}
                    </button>
                  )}
                </div>
                <p className="text-sm leading-6 text-foreground">
                  {item.summary}
                </p>
              </li>
            );
          })}
        </ol>
      )}

      <p className="whitespace-pre-wrap break-words text-sm leading-6 text-foreground">
        {message.content}
      </p>

      {message.highlights && message.highlights.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="mr-1 text-[11px] font-medium text-muted-foreground">
            Key takeaways:
          </span>
          {message.highlights.map((point) => (
            <span
              key={point}
              className="rounded-md border border-border bg-surface-muted/70 px-2 py-0.5 text-[11px] text-foreground"
            >
              {point}
            </span>
          ))}
        </div>
      )}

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
                  className={`cursor-pointer rounded-full border px-2.5 py-1 text-xs font-medium transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${meta.badgeClass} ${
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

      {isLatest &&
        !isResponding &&
        onFollowUp &&
        message.followUps &&
        message.followUps.length > 0 && (
          <div className="border-t border-border/80 pt-3">
            <p className="mb-2 text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
              Suggested Follow-ups
            </p>
            <div className="flex flex-wrap gap-2">
              {message.followUps.map((question) => (
                <button
                  key={question}
                  type="button"
                  onClick={() => onFollowUp(question)}
                  className="cursor-pointer rounded-lg border border-border bg-surface-muted/60 px-2.5 py-1.5 text-left text-xs font-medium text-foreground transition-colors hover:border-accent/60 hover:bg-surface-muted hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                >
                  {question}
                </button>
              ))}
            </div>
          </div>
        )}
    </AssistantFrame>
  );
}

/**
 * Displays an inline loading indicator while ChronoGraph prepares a response.
 */
export function AssistantTypingBubble() {
  return (
    <AssistantFrame metaLabel="Generating...">
      <div
        role="status"
        aria-live="polite"
        className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground"
      >
        <svg
          aria-hidden="true"
          viewBox="0 0 24 24"
          fill="none"
          className="h-4 w-4 shrink-0 animate-spin text-accent"
        >
          <circle
            cx="12"
            cy="12"
            r="9"
            stroke="currentColor"
            strokeWidth="2.5"
            className="opacity-25"
          />
          <path
            fill="currentColor"
            d="M12 3a9 9 0 0 1 9 9h-2.5A6.5 6.5 0 0 0 12 5.5V3Z"
          />
        </svg>

        <span>Querying temporal graph &amp; citations...</span>

        <span className="flex items-center gap-1" aria-hidden="true">
          <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-accent [animation-delay:-0.2s]" />
          <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-accent [animation-delay:-0.1s]" />
          <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-accent" />
        </span>
      </div>
    </AssistantFrame>
  );
}
