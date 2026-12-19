"use client";

import { useEffect, useRef } from "react";
import { STARTER_PROMPTS } from "@/data/samplePrompts";
import type { ChatMessage, Citation } from "@/data/types";
import { AssistantMessage, AssistantTypingBubble } from "./AssistantMessage";
import { UserMessage } from "./UserMessage";

interface ChatMessageListProps {
  messages: ChatMessage[];
  isResponding?: boolean;
  selectedCitationId: string | null;
  onSelectCitation: (citation: Citation) => void;
  onSelectPrompt: (question: string) => void;
}

/**
 * Scrollable conversation area rendering user messages, assistant responses, and starter prompts.
 */
export function ChatMessageList({
  messages,
  isResponding = false,
  selectedCitationId,
  onSelectCitation,
  onSelectPrompt,
}: ChatMessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);
  const prevCountRef = useRef(messages.length);

  useEffect(() => {
    if (messages.length > prevCountRef.current || isResponding) {
      bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }
    prevCountRef.current = messages.length;
  }, [messages.length, isResponding]);

  if (messages.length === 0 && !isResponding) {
    return (
      <div className="chat-scrollbar flex flex-1 flex-col items-center justify-center overflow-y-auto bg-background/35 px-4 py-8 sm:px-6">
        <div className="w-full max-w-2xl space-y-6">
          <div className="space-y-2 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-accent/10 text-base font-bold text-accent">
              CG
            </div>
            <h2 className="text-xl font-semibold tracking-tight text-foreground">
              Explore Engineering History Over Time
            </h2>
            <p className="mx-auto max-w-lg text-sm text-muted-foreground">
              Ask about past architecture shifts, trade-offs, and key decision
              makers across Slack, GitHub pull requests, and Jira tickets.
            </p>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-1">
            {STARTER_PROMPTS.map((prompt) => (
              <button
                key={prompt.id}
                type="button"
                onClick={() => onSelectPrompt(prompt.question)}
                className="cursor-pointer rounded-xl border border-border bg-surface p-4 text-left shadow-2xs transition-colors hover:border-accent/60 hover:bg-surface-muted/60"
              >
                <div className="flex items-center justify-between gap-2 text-xs text-muted-foreground">
                  <span className="font-semibold text-accent">{prompt.topic}</span>
                  <span className="font-mono">{prompt.timeframe}</span>
                </div>
                <p className="mt-1.5 text-sm font-medium text-foreground">
                  {prompt.question}
                </p>
              </button>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="chat-scrollbar flex-1 overflow-y-auto bg-background/35 px-4 py-5 sm:px-6">
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-6">
        <div className="flex items-center justify-center">
          <span className="rounded-full border border-border bg-surface px-3 py-0.5 font-mono text-[11px] text-muted-foreground">
            {messages.length} {messages.length === 1 ? "message" : "messages"} in
            conversation
          </span>
        </div>

        {messages.map((message, index) =>
          message.role === "user" ? (
            <UserMessage key={message.id} message={message} />
          ) : (
            <AssistantMessage
              key={message.id}
              message={message}
              selectedCitationId={selectedCitationId}
              onSelectCitation={onSelectCitation}
              isLatest={index === messages.length - 1}
              isResponding={isResponding}
              onFollowUp={onSelectPrompt}
            />
          ),
        )}
        {isResponding && <AssistantTypingBubble />}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
