"use client";

import { useEffect, useRef, type FormEvent, type KeyboardEvent } from "react";

interface ChatInputProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  isSubmitting?: boolean;
  focusKey?: number;
}

const MAX_TEXTAREA_HEIGHT_PX = 144;

/**
 * Message input box and Send button anchored at the bottom of the chat workspace.
 */
export function ChatInput({
  value,
  onChange,
  onSubmit,
  isSubmitting = false,
  focusKey,
}: ChatInputProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const initialFocusHandledRef = useRef(false);
  const trimmed = value.trim();
  const canSubmit = trimmed.length > 0 && !isSubmitting;

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, MAX_TEXTAREA_HEIGHT_PX)}px`;
  }, [value]);

  useEffect(() => {
    if (!initialFocusHandledRef.current) {
      initialFocusHandledRef.current = true;
      return;
    }
    textareaRef.current?.focus();
  }, [focusKey]);

  function submitAndFocus() {
    if (!canSubmit) return;
    onSubmit();
    textareaRef.current?.focus();
  }

  function handleFormSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    submitAndFocus();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      submitAndFocus();
    }
  }

  return (
    <form
      onSubmit={handleFormSubmit}
      className="border-t border-border bg-surface/95 px-4 py-3.5 sm:px-6"
    >
      <div className="mx-auto max-w-3xl space-y-2">
        <div className="flex items-end gap-2 rounded-2xl border border-border bg-background px-3.5 py-2.5 transition-shadow focus-within:border-accent focus-within:ring-2 focus-within:ring-accent/15">
          <textarea
            ref={textareaRef}
            rows={1}
            value={value}
            onChange={(event) => onChange(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask how a system changed over time..."
            aria-label="Message input box"
            className="max-h-36 min-h-[24px] flex-1 resize-none bg-transparent text-sm leading-6 text-foreground placeholder:text-muted-foreground focus:outline-none"
          />

          {value.length > 0 && !isSubmitting && (
            <button
              type="button"
              onClick={() => {
                onChange("");
                textareaRef.current?.focus();
              }}
              aria-label="Clear message input"
              title="Clear input"
              className="flex h-9 w-8 shrink-0 cursor-pointer items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-surface-muted hover:text-foreground"
            >
              <svg
                aria-hidden="true"
                viewBox="0 0 20 20"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.75"
                className="h-4 w-4"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="m6 6 8 8M14 6l-8 8"
                />
              </svg>
            </button>
          )}

          <button
            type="submit"
            disabled={!canSubmit}
            aria-label="Send message"
            className="inline-flex h-9 shrink-0 cursor-pointer items-center gap-1.5 rounded-xl bg-accent px-3.5 text-xs font-semibold text-accent-foreground transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <span>{isSubmitting ? "Sending..." : "Send"}</span>
            {!isSubmitting && (
              <svg
                aria-hidden="true"
                viewBox="0 0 20 20"
                fill="currentColor"
                className="h-3.5 w-3.5"
              >
                <path d="M3.105 2.288a.75.75 0 0 0-.826.95l1.414 4.926A1.5 1.5 0 0 0 5.135 9.25h6.115a.75.75 0 0 1 0 1.5H5.135a1.5 1.5 0 0 0-1.442 1.086l-1.414 4.926a.75.75 0 0 0 .826.95 28.897 28.897 0 0 0 15.293-7.155.75.75 0 0 0 0-1.114A28.897 28.897 0 0 0 3.105 2.288Z" />
              </svg>
            )}
          </button>
        </div>

        <p className="text-center text-[11px] text-muted-foreground">
          Press{" "}
          <kbd className="rounded border border-border bg-surface-muted px-1 py-0.5 font-mono text-[10px]">
            Enter
          </kbd>{" "}
          to send ·{" "}
          <kbd className="rounded border border-border bg-surface-muted px-1 py-0.5 font-mono text-[10px]">
            Shift + Enter
          </kbd>{" "}
          for a new line
        </p>
      </div>
    </form>
  );
}
