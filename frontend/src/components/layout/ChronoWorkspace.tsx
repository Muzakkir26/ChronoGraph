"use client";

import { useState } from "react";
import { ChatInterface } from "@/components/chat/ChatInterface";
import { GraphContextPanel } from "@/components/graph/GraphContextPanel";
import { INITIAL_CITATIONS } from "@/data/sampleConversation";
import type { Citation } from "@/data/types";

/**
 * Coordinates active chat conversation state with the companion citation/graph panel.
 */
export function ChronoWorkspace() {
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(
    INITIAL_CITATIONS[0] ?? null,
  );

  return (
    <main className="mx-auto grid min-h-0 w-full max-w-7xl flex-1 grid-cols-1 gap-5 px-4 py-5 sm:px-6 lg:grid-cols-12">
      <div className="flex min-h-0 flex-col lg:col-span-8">
        <ChatInterface
          selectedCitationId={selectedCitation?.id ?? null}
          onSelectCitation={setSelectedCitation}
        />
      </div>
      <div className="flex min-h-0 flex-col lg:col-span-4">
        <GraphContextPanel selectedCitation={selectedCitation} />
      </div>
    </main>
  );
}
