"use client";

import { useEffect, useState } from "react";
import type { ChatMessage } from "@/data/types";

interface UserMessageProps {
  message: ChatMessage;
}

/**
 * Renders a submitted user message bubble aligned to the right of the conversation stream.
 */
export function UserMessage({ message }: UserMessageProps) {
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!copied) return;
    const timer = window.setTimeout(() => setCopied(false), 2000);
    return () => window.clearTimeout(timer);
  }, [copied]);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <article
      aria-label="User message"
      className="group flex items-start justify-end gap-2.5"
    >
      <div className="flex max-w-[85%] flex-col items-end gap-1 sm:max-w-[75%]">
        <div className="rounded-2xl rounded-br-sm bg-accent px-4 py-3 text-sm leading-relaxed text-accent-foreground shadow-sm">
          <p className="whitespace-pre-wrap break-words">{message.content}</p>
        </div>

        <div className="flex items-center gap-2 px-1 text-[11px] text-muted-foreground">
          <button
            type="button"
            onClick={handleCopy}
            aria-label="Copy user message"
            className="cursor-pointer rounded px-1.5 py-0.5 font-medium text-muted-foreground opacity-0 transition-opacity hover:bg-surface-muted hover:text-foreground focus:opacity-100 group-hover:opacity-100"
          >
            {copied ? "Copied" : "Copy"}
          </button>
          <span>You · {message.createdAt}</span>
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
