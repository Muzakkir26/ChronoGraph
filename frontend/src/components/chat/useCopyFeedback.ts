"use client";

import { useEffect, useState } from "react";

const COPY_FEEDBACK_DURATION_MS = 2000;

/**
 * Provides clipboard copy behavior with a timed confirmation state.
 */
export function useCopyFeedback() {
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!copied) return;
    const timer = window.setTimeout(
      () => setCopied(false),
      COPY_FEEDBACK_DURATION_MS,
    );
    return () => window.clearTimeout(timer);
  }, [copied]);

  async function copyText(text: string) {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return { copied, copyText };
}
