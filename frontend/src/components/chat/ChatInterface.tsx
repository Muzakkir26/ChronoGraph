"use client";

import { useState } from "react";
import {
  INITIAL_CITATIONS,
  INITIAL_CONVERSATION,
} from "@/data/sampleConversation";
import type { ChatMessage, Citation } from "@/data/types";
import { ChatInput } from "./ChatInput";
import { ChatMessageList } from "./ChatMessageList";

interface ChatInterfaceProps {
  selectedCitationId: string | null;
  onSelectCitation: (citation: Citation | null, focusMobile?: boolean) => void;
}

function formatCurrentTime(): string {
  return new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function buildPendingResponse(question: string, timeLabel: string): ChatMessage {
  return {
    id: `msg-assistant-${Date.now()}`,
    role: "assistant",
    createdAt: timeLabel,
    content: `Query queued: "${question}". Live Cypher retrieval and cited timeline responses will appear here once connected to the backend API.`,
  };
}

/**
 * Main ChronoGraph chat container with conversation header, message stream, and composer.
 */
export function ChatInterface({
  selectedCitationId,
  onSelectCitation,
}: ChatInterfaceProps) {
  const [messages, setMessages] = useState<ChatMessage[]>(INITIAL_CONVERSATION);
  const [draft, setDraft] = useState("");

  function submitQuestion(rawQuestion: string) {
    const question = rawQuestion.trim();
    if (!question) return;

    const timestamp = formatCurrentTime();
    const userMessage: ChatMessage = {
      id: `msg-user-${Date.now()}`,
      role: "user",
      content: question,
      createdAt: timestamp,
    };
    const assistantReply = buildPendingResponse(question, timestamp);

    setMessages((prev) => [...prev, userMessage, assistantReply]);
    setDraft("");
  }

  return (
    <section
      aria-label="ChronoGraph Chat Interface"
      className="flex min-h-[540px] flex-1 flex-col overflow-hidden rounded-2xl border border-border bg-surface shadow-sm lg:min-h-0"
    >
      <div className="flex shrink-0 items-center justify-between gap-3 border-b border-border px-4 py-3 sm:px-6">
        <div className="flex items-center gap-2.5">
          <span
            aria-hidden="true"
            className="h-2 w-2 rounded-full bg-emerald-500"
          />
          <div>
            <h2 className="text-sm font-semibold text-foreground">
              Timeline Conversation
            </h2>
            <p className="text-xs text-muted-foreground">
              Chronological answers backed by graph triples and citations
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {messages.length === 0 ? (
            <button
              type="button"
              onClick={() => {
                setMessages(INITIAL_CONVERSATION);
                onSelectCitation(INITIAL_CITATIONS[0] ?? null, false);
              }}
              className="cursor-pointer rounded-lg border border-border bg-surface-muted px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:border-accent/50"
            >
              Load Example
            </button>
          ) : (
            <button
              type="button"
              onClick={() => {
                setMessages([]);
                onSelectCitation(null, false);
              }}
              className="cursor-pointer rounded-lg border border-border bg-surface-muted px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:border-accent/50"
            >
              New Chat
            </button>
          )}
        </div>
      </div>

      <ChatMessageList
        messages={messages}
        selectedCitationId={selectedCitationId}
        onSelectCitation={onSelectCitation}
        onSelectPrompt={submitQuestion}
      />

      <ChatInput
        value={draft}
        onChange={setDraft}
        onSubmit={() => submitQuestion(draft)}
      />
    </section>
  );
}
