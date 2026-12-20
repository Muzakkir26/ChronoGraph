"use client";

import { useEffect, useRef } from "react";
import { BrandLogo } from "@/components/layout/BrandLogo";
import { STARTER_PROMPTS } from "@/data/samplePrompts";
import type { ChatErrorState, ChatMessage, Citation } from "@/data/types";
import { AssistantMessage, AssistantTypingBubble } from "./AssistantMessage";
import { UserMessage } from "./UserMessage";

interface ChatMessageListProps {
  messages: ChatMessage[];
  isResponding?: boolean;
  error?: ChatErrorState | null;
  selectedCitationId: string | null;
  onSelectCitation: (citation: Citation) => void;
  onSelectPrompt: (question: string) => void;
  onLoadSampleThread?: () => void;
  onRetryError?: () => void;
  onDismissError?: () => void;
}

interface ErrorAlertBannerProps {
  error: ChatErrorState;
  onRetry?: () => void;
  onDismiss?: () => void;
}

function ErrorAlertBanner({
  error,
  onRetry,
  onDismiss,
}: ErrorAlertBannerProps) {
  return (
    <div
      role="alert"
      aria-live="assertive"
      className="flex flex-col gap-3 rounded-2xl border border-danger-border bg-danger-soft p-4 text-sm shadow-2xs sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-start gap-3">
        <svg
          aria-hidden="true"
          viewBox="0 0 20 20"
          fill="currentColor"
          className="mt-0.5 h-5 w-5 shrink-0 text-danger"
        >
          <path
            fillRule="evenodd"
            d="M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0Zm-8-5a.75.75 0 0 1 .75.75v4.5a.75.75 0 0 1-1.5 0v-4.5A.75.75 0 0 1 10 5Zm0 10a1 1 0 1 0 0-2 1 1 0 0 0 0 2Z"
            clipRule="evenodd"
          />
        </svg>

        <div className="space-y-1">
          <p className="font-semibold text-foreground">
            Could not generate a response
          </p>
          <p className="text-xs leading-5 text-muted-foreground">
            {error.message}
          </p>
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-2 self-end sm:self-center">
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="cursor-pointer rounded-lg border border-danger-border bg-surface px-3 py-1.5 text-xs font-semibold text-danger transition-colors hover:bg-surface-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger"
          >
            Retry
          </button>
        )}
        {onDismiss && (
          <button
            type="button"
            onClick={onDismiss}
            className="cursor-pointer rounded-lg border border-border bg-surface px-3 py-1.5 text-xs font-medium text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
          >
            Dismiss
          </button>
        )}
      </div>
    </div>
  );
}

/**
 * Scrollable conversation area rendering user messages, assistant responses, loading, error, and empty states.
 */
export function ChatMessageList({
  messages,
  isResponding = false,
  error = null,
  selectedCitationId,
  onSelectCitation,
  onSelectPrompt,
  onLoadSampleThread,
  onRetryError,
  onDismissError,
}: ChatMessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);
  const prevCountRef = useRef(messages.length);

  useEffect(() => {
    if (messages.length > prevCountRef.current || isResponding || error) {
      bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }
    prevCountRef.current = messages.length;
  }, [messages.length, isResponding, error]);

  if (messages.length === 0 && !isResponding) {
    return (
      <div
        aria-label="Empty conversation state"
        className="chat-scrollbar flex min-h-0 flex-1 flex-col items-center justify-center overflow-y-auto bg-background/40 px-4 py-6 sm:px-6 sm:py-8"
      >
        <div className="w-full max-w-2xl space-y-6">
          {error && (
            <ErrorAlertBanner
              error={error}
              onRetry={onRetryError}
              onDismiss={onDismissError}
            />
          )}

          <div className="space-y-2.5 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl border border-accent/20 bg-accent-soft text-accent shadow-2xs">
              <BrandLogo className="h-6 w-6" />
            </div>
            <h2 className="text-lg font-semibold tracking-tight text-foreground sm:text-xl">
              Explore Engineering History Over Time
            </h2>
            <p className="mx-auto max-w-lg text-sm leading-relaxed text-muted-foreground">
              No messages in this chat yet. Ask about architecture shifts,
              trade-offs, and key contributors across Slack, GitHub PRs, and
              Jira tickets.
            </p>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-1">
            {STARTER_PROMPTS.map((prompt) => (
              <button
                key={prompt.id}
                type="button"
                onClick={() => onSelectPrompt(prompt.question)}
                className="cursor-pointer rounded-xl border border-border bg-surface p-4 text-left shadow-2xs transition-colors hover:border-accent/60 hover:bg-surface-muted/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
              >
                <div className="flex items-center justify-between gap-2 text-xs text-muted-foreground">
                  <span className="font-semibold text-accent">{prompt.topic}</span>
                  <span className="font-mono tabular-nums">{prompt.timeframe}</span>
                </div>
                <p className="mt-1.5 text-sm font-medium leading-snug text-foreground">
                  {prompt.question}
                </p>
              </button>
            ))}
          </div>

          {onLoadSampleThread && (
            <div className="flex justify-center pt-1">
              <button
                type="button"
                onClick={onLoadSampleThread}
                className="cursor-pointer rounded-xl border border-border bg-surface px-4 py-2 text-xs font-semibold text-foreground shadow-2xs transition-colors hover:border-accent/60 hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
              >
                Load Example Conversation
              </button>
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div
      role="log"
      aria-label="Conversation messages"
      aria-busy={isResponding}
      className="chat-scrollbar min-h-0 flex-1 overflow-y-auto bg-background/40 px-3.5 py-4 sm:px-6 sm:py-5"
    >
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-5 sm:gap-6">
        <div className="flex items-center justify-center">
          <span className="rounded-full border border-border bg-surface px-3 py-0.5 font-mono text-[11px] tabular-nums text-muted-foreground">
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

        {error && !isResponding && (
          <ErrorAlertBanner
            error={error}
            onRetry={onRetryError}
            onDismiss={onDismissError}
          />
        )}

        <div ref={bottomRef} />
      </div>
    </div>
  );
}
