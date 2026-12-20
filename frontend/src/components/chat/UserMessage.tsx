"use client";

import type { ChatMessage } from "@/data/types";
import { useCopyFeedback } from "./useCopyFeedback";

interface UserMessageProps {
  message: ChatMessage;
}

/**
 * Renders a submitted user message bubble aligned to the right of the conversation stream.
 */
export function UserMessage({ message }: UserMessageProps) {
  const { copied, copyText } = useCopyFeedback();

  return (
    <article
      aria-label="User message"
      className="group flex items-start justify-end gap-2 sm:gap-2.5"
    >
      <div className="flex max-w-[88%] flex-col items-end gap-1.5 sm:max-w-[75%]">
        <div className="rounded-2xl rounded-br-xs bg-accent px-4 py-3 text-sm leading-relaxed text-accent-foreground shadow-sm">
          <p className="whitespace-pre-wrap break-words">{message.content}</p>
        </div>

        <div className="flex items-center gap-2 px-1 text-[11px] text-muted-foreground">
          <button
            type="button"
            onClick={() => copyText(message.content)}
            aria-label="Copy user message"
            className="cursor-pointer rounded px-1.5 py-0.5 font-medium text-muted-foreground opacity-75 transition-opacity hover:bg-surface-muted hover:text-foreground focus-visible:opacity-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent sm:opacity-0 sm:group-hover:opacity-100"
          >
            {copied ? "Copied" : "Copy"}
          </button>
          <span className="font-medium text-foreground/80">You</span>
          <span aria-hidden="true">·</span>
          <time
            dateTime={message.isoTimestamp}
            title={message.isoTimestamp ?? message.createdAt}
            className="font-mono tabular-nums"
          >
            {message.createdAt}
          </time>
        </div>
      </div>

      <div
        aria-hidden="true"
        className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-accent/30 bg-accent-soft text-[11px] font-semibold text-accent"
      >
        You
      </div>
    </article>
  );
}
