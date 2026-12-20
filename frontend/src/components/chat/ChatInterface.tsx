"use client";

import { useState } from "react";
import type { ChatErrorState, ChatMessage, Citation } from "@/data/types";
import { ChatInput } from "./ChatInput";
import { ChatMessageList } from "./ChatMessageList";

interface ChatInterfaceProps {
  threadTitle: string;
  messages: ChatMessage[];
  isResponding?: boolean;
  error?: ChatErrorState | null;
  inputFocusKey?: number;
  selectedCitationId: string | null;
  onSelectCitation: (citation: Citation | null, focusMobile?: boolean) => void;
  onSubmitQuestion: (question: string) => void;
  onNewChat: () => void;
  onLoadSampleThread: () => void;
  onRetryError?: () => void;
  onDismissError?: () => void;
}

/**
 * Main ChronoGraph chat container with conversation header, message stream, and composer.
 */
export function ChatInterface({
  threadTitle,
  messages,
  isResponding = false,
  error = null,
  inputFocusKey,
  selectedCitationId,
  onSelectCitation,
  onSubmitQuestion,
  onNewChat,
  onLoadSampleThread,
  onRetryError,
  onDismissError,
}: ChatInterfaceProps) {
  const [draft, setDraft] = useState("");

  function handleSend(rawQuestion: string) {
    if (isResponding) return;
    const question = rawQuestion.trim();
    if (!question) return;
    onSubmitQuestion(question);
    setDraft("");
  }

  const statusDotClass = error
    ? "bg-danger"
    : isResponding
      ? "animate-pulse bg-warning"
      : "bg-success";

  return (
    <section
      aria-label="ChronoGraph Chat Interface"
      className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-2xl border border-border bg-surface shadow-sm"
    >
      <div className="flex shrink-0 items-center justify-between gap-3 border-b border-border px-3.5 py-2.5 sm:px-6 sm:py-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <span
            aria-hidden="true"
            className={`h-2 w-2 shrink-0 rounded-full ${statusDotClass}`}
          />
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h2 className="truncate text-sm font-semibold tracking-tight text-foreground">
                {messages.length > 0 ? threadTitle : "New Timeline Chat"}
              </h2>
              {messages.length > 0 && (
                <span className="hidden rounded-md bg-surface-muted px-1.5 py-0.5 font-mono text-[10px] font-medium tabular-nums text-muted-foreground sm:inline">
                  {messages.length} msgs
                </span>
              )}
            </div>
            <p className="truncate text-xs text-muted-foreground">
              {error
                ? "Response interrupted — retry or dismiss below"
                : isResponding
                  ? "Retrieving dated graph triples and citations..."
                  : "Chronological answers backed by graph triples and citations"}
            </p>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          <span
            title="Using temporary mock responses until backend API is connected"
            className="hidden rounded-full border border-border bg-surface-muted/70 px-2.5 py-1 text-[11px] font-medium text-muted-foreground sm:inline-flex"
          >
            Mock Data
          </span>
          {messages.length === 0 ? (
            <button
              type="button"
              onClick={onLoadSampleThread}
              className="cursor-pointer rounded-lg border border-border bg-surface-muted px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:border-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              Load Example
            </button>
          ) : (
            <button
              type="button"
              onClick={onNewChat}
              className="cursor-pointer rounded-lg border border-border bg-surface-muted px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:border-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              New Chat
            </button>
          )}
        </div>
      </div>

      <ChatMessageList
        messages={messages}
        isResponding={isResponding}
        error={error}
        selectedCitationId={selectedCitationId}
        onSelectCitation={(citation) => onSelectCitation(citation)}
        onSelectPrompt={handleSend}
        onLoadSampleThread={onLoadSampleThread}
        onRetryError={onRetryError}
        onDismissError={onDismissError}
      />

      <ChatInput
        value={draft}
        onChange={setDraft}
        onSubmit={() => handleSend(draft)}
        isSubmitting={isResponding}
        focusKey={inputFocusKey}
      />
    </section>
  );
}
