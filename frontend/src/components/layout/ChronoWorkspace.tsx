"use client";

import { useState } from "react";
import { ChatInterface } from "@/components/chat/ChatInterface";
import { GraphContextPanel } from "@/components/graph/GraphContextPanel";
import { INITIAL_CITATIONS } from "@/data/sampleConversation";
import type { Citation } from "@/data/types";

type MobilePane = "chat" | "context";

/**
 * Coordinates active chat conversation state with the companion citation/graph panel.
 */
export function ChronoWorkspace() {
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(
    INITIAL_CITATIONS[0] ?? null,
  );
  const [mobilePane, setMobilePane] = useState<MobilePane>("chat");

  function handleSelectCitation(
    citation: Citation | null,
    focusMobile = true,
  ) {
    setSelectedCitation(citation);
    if (citation && focusMobile) {
      setMobilePane("context");
    }
  }

  return (
    <main className="mx-auto flex min-h-0 w-full max-w-7xl flex-1 flex-col gap-4 px-4 py-4 sm:px-6 sm:py-5">
      <div
        role="tablist"
        aria-label="Workspace view"
        className="grid grid-cols-2 gap-1 rounded-xl border border-border bg-surface p-1 lg:hidden"
      >
        <button
          type="button"
          role="tab"
          aria-selected={mobilePane === "chat"}
          onClick={() => setMobilePane("chat")}
          className={`cursor-pointer rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
            mobilePane === "chat"
              ? "bg-accent text-accent-foreground"
              : "text-muted-foreground hover:text-foreground"
          }`}
        >
          Chat
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={mobilePane === "context"}
          onClick={() => setMobilePane("context")}
          className={`cursor-pointer rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
            mobilePane === "context"
              ? "bg-accent text-accent-foreground"
              : "text-muted-foreground hover:text-foreground"
          }`}
        >
          Graph &amp; Citations
        </button>
      </div>

      <div className="grid min-h-0 flex-1 grid-cols-1 gap-5 lg:grid-cols-12">
        <div
          className={`${mobilePane === "chat" ? "flex" : "hidden"} min-h-0 flex-col lg:col-span-8 lg:flex`}
        >
          <ChatInterface
            selectedCitationId={selectedCitation?.id ?? null}
            onSelectCitation={handleSelectCitation}
          />
        </div>
        <div
          className={`${mobilePane === "context" ? "flex" : "hidden"} min-h-0 flex-col lg:col-span-4 lg:flex`}
        >
          <GraphContextPanel selectedCitation={selectedCitation} />
        </div>
      </div>
    </main>
  );
}
