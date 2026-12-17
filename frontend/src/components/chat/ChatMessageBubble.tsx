"use client";

import { useEffect, useState } from "react";
import { SOURCE_BADGE_META } from "@/data/sampleConversation";
import type { ChatMessage, Citation } from "@/data/types";

interface ChatMessageBubbleProps {
  message: ChatMessage;
  selectedCitationId: string | null;
  onSelectCitation: (citation: Citation) => void;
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

/**
 * Renders a single user or ChronoGraph assistant message bubble.
 */
export function ChatMessageBubble({
  message,
  selectedCitationId,
  onSelectCitation,
}: ChatMessageBubbleProps) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === "user";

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

  if (isUser) {
    return (
      <div className="flex flex-col items-end gap-1">
        <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-accent px-4 py-3 text-sm leading-relaxed text-accent-foreground shadow-sm sm:max-w-[75%]">
          {message.content}
        </div>
        <span className="px-1 text-[11px] text-muted-foreground">
          You · {message.createdAt}
        </span>
      </div>
    );
  }

  const citationMap = new Map(
    (message.citations ?? []).map((citation) => [citation.id, citation]),
  );

  return (
    <div className="flex items-start gap-3">
      <div
        aria-hidden="true"
        className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border bg-surface-muted text-xs font-bold text-accent"
      >
        CG
      </div>

      <div className="min-w-0 flex-1 space-y-1.5">
        <div className="flex items-center justify-between gap-2 text-xs text-muted-foreground">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-foreground">ChronoGraph</span>
            <span>·</span>
            <span>{message.createdAt}</span>
          </div>

          <button
            type="button"
            onClick={handleCopy}
            aria-label="Copy response"
            className="cursor-pointer rounded-md border border-transparent px-2 py-0.5 text-[11px] font-medium text-muted-foreground transition-colors hover:border-border hover:bg-surface-muted hover:text-foreground"
          >
            {copied ? "Copied" : "Copy"}
          </button>
        </div>

        <div className="space-y-4 rounded-2xl rounded-tl-sm border border-border bg-surface-muted/45 p-4 text-sm leading-relaxed text-foreground sm:p-5">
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

          <p className="text-sm leading-6 text-foreground">{message.content}</p>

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
        </div>
      </div>
    </div>
  );
}
