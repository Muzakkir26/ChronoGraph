"use client";

import { useState } from "react";
import type { ChatMessage, Citation } from "@/data/types";
import { ChatInput } from "./ChatInput";
import { ChatMessageList } from "./ChatMessageList";

interface ChatInterfaceProps {
  threadTitle: string;
  messages: ChatMessage[];
  isResponding?: boolean;
  inputFocusKey?: number;
  selectedCitationId: string | null;
  onSelectCitation: (citation: Citation | null, focusMobile?: boolean) => void;
  onSubmitQuestion: (question: string) => void;
  onNewChat: () => void;
  onLoadSampleThread: () => void;
}

/**
 * Main ChronoGraph chat container with conversation header, message stream, and composer.
 */
export function ChatInterface({
  threadTitle,
  messages,
  isResponding = false,
  inputFocusKey,
  selectedCitationId,
  onSelectCitation,
  onSubmitQuestion,
  onNewChat,
  onLoadSampleThread,
}: ChatInterfaceProps) {
  const [draft, setDraft] = useState("");

  function handleSend(rawQuestion: string) {
    if (isResponding) return;
    const question = rawQuestion.trim();
    if (!question) return;
    onSubmitQuestion(question);
    setDraft("");
  }

  return (
    <section
      aria-label="ChronoGraph Chat Interface"
      className="flex min-h-[540px] flex-1 flex-col overflow-hidden rounded-2xl border border-border bg-surface shadow-sm lg:min-h-0"
    >
      <div className="flex shrink-0 items-center justify-between gap-3 border-b border-border px-4 py-3 sm:px-6">
        <div className="flex min-w-0 items-center gap-2.5">
          <span
            aria-hidden="true"
            className={`h-2 w-2 shrink-0 rounded-full ${
              isResponding ? "animate-pulse bg-amber-500" : "bg-emerald-500"
            }`}
          />
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h2 className="truncate text-sm font-semibold text-foreground">
                {messages.length > 0 ? threadTitle : "New Timeline Chat"}
              </h2>
              {messages.length > 0 && (
                <span className="hidden rounded-md bg-surface-muted px-1.5 py-0.5 font-mono text-[10px] font-medium text-muted-foreground sm:inline">
                  {messages.length} msgs
                </span>
              )}
            </div>
            <p className="truncate text-xs text-muted-foreground">
              {isResponding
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
              className="cursor-pointer rounded-lg border border-border bg-surface-muted px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:border-accent/50"
            >
              Load Example
            </button>
          ) : (
            <button
              type="button"
              onClick={onNewChat}
              className="cursor-pointer rounded-lg border border-border bg-surface-muted px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:border-accent/50"
            >
              New Chat
            </button>
          )}
        </div>
      </div>

      <ChatMessageList
        messages={messages}
        isResponding={isResponding}
        selectedCitationId={selectedCitationId}
        onSelectCitation={(citation) => onSelectCitation(citation)}
        onSelectPrompt={handleSend}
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
