"use client";

import { useEffect, useRef, useState } from "react";
import { ChatInterface } from "@/components/chat/ChatInterface";
import { GraphContextPanel } from "@/components/graph/GraphContextPanel";
import { getGraphDatasetForThread } from "@/data/graphData";
import {
  buildMockAssistantResponse,
  MOCK_TOPIC_CITATIONS,
} from "@/data/mockResponder";
import {
  collectThreadCitations,
  getFirstCitation,
  INITIAL_CONVERSATION_THREADS,
} from "@/data/sampleConversation";
import { getTimelineDatasetForThread } from "@/data/timelineData";
import type {
  ChatErrorState,
  ChatMessage,
  Citation,
  ConversationThread,
  NavSectionId,
} from "@/data/types";
import { AppHeader } from "./AppHeader";
import { Sidebar } from "./Sidebar";
import { SourcesView } from "./SourcesView";

type MobilePane = "chat" | "context";

export type ResponseGenerator = (
  question: string,
  previousMessages: ChatMessage[],
) => ChatMessage | Promise<ChatMessage>;

interface ChronoWorkspaceProps {
  initialThreads?: ConversationThread[];
  responseDelayMs?: number;
  onGenerateResponse?: ResponseGenerator;
}

const DEFAULT_RESPONSE_DELAY_MS = 450;

function buildTimestampMeta(): { display: string; iso: string } {
  const now = new Date();
  return {
    display: now.toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    }),
    iso: now.toISOString(),
  };
}

function buildThreadTitle(question: string): string {
  const clean = question.replace(/\s+/g, " ").trim();
  if (clean.length <= 42) return clean;
  return `${clean.slice(0, 39)}...`;
}

/**
 * Coordinates sidebar navigation, conversation history, active chat messages, and graph context.
 */
export function ChronoWorkspace({
  initialThreads = INITIAL_CONVERSATION_THREADS,
  responseDelayMs = DEFAULT_RESPONSE_DELAY_MS,
  onGenerateResponse,
}: ChronoWorkspaceProps = {}) {
  const [threads, setThreads] = useState<ConversationThread[]>(initialThreads);
  const [activeThreadId, setActiveThreadId] = useState<string | null>(
    initialThreads[0]?.id ?? null,
  );
  const [selectedCitationId, setSelectedCitationId] = useState<string | null>(
    getFirstCitation(initialThreads[0]?.messages ?? [])?.id ?? null,
  );
  const [activeSection, setActiveSection] = useState<NavSectionId>("chat");
  const [mobilePane, setMobilePane] = useState<MobilePane>("chat");
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);
  const [respondingThreadId, setRespondingThreadId] = useState<string | null>(
    null,
  );
  const [chatError, setChatError] = useState<ChatErrorState | null>(null);
  const [inputFocusKey, setInputFocusKey] = useState(0);

  const activeThreadIdRef = useRef(activeThreadId);
  const pendingTimersRef = useRef<Map<string, number>>(new Map());
  const requestSeqRef = useRef<Map<string, number>>(new Map());

  useEffect(() => {
    activeThreadIdRef.current = activeThreadId;
  }, [activeThreadId]);

  useEffect(() => {
    const timers = pendingTimersRef.current;
    const sequences = requestSeqRef.current;
    return () => {
      for (const timer of timers.values()) {
        window.clearTimeout(timer);
      }
      timers.clear();
      sequences.clear();
    };
  }, []);

  const activeThread =
    threads.find((thread) => thread.id === activeThreadId) ?? null;
  const activeMessages = activeThread?.messages ?? [];
  const activeThreadCitations = collectThreadCitations(activeMessages);
  const selectedCitation = selectedCitationId
    ? (activeThreadCitations.find((c) => c.id === selectedCitationId) ??
      threads
        .flatMap((thread) => collectThreadCitations(thread.messages))
        .find((c) => c.id === selectedCitationId) ??
      MOCK_TOPIC_CITATIONS.find((c) => c.id === selectedCitationId) ??
      null)
    : null;
  const activeGraphDataset = getGraphDatasetForThread(
    activeThreadId,
    activeMessages,
  );
  const activeTimelineDataset = getTimelineDatasetForThread(
    activeThreadId,
    activeMessages,
  );
  const isActiveThreadResponding =
    activeThreadId !== null && respondingThreadId === activeThreadId;
  const activeThreadError =
    chatError && chatError.threadId === activeThreadId ? chatError : null;

  function handleSelectCitationById(citationId: string) {
    setSelectedCitationId(citationId);
  }

  function handleClearCitation() {
    setSelectedCitationId(null);
  }

  function clearThreadTimer(threadId: string) {
    const existing = pendingTimersRef.current.get(threadId);
    if (existing !== undefined) {
      window.clearTimeout(existing);
      pendingTimersRef.current.delete(threadId);
    }
  }

  function handleSelectCitation(
    citation: Citation | null,
    focusMobile = true,
  ) {
    setSelectedCitationId(citation?.id ?? null);
    if (citation && focusMobile) {
      setMobilePane("context");
    }
  }

  function handleNewChat() {
    setActiveThreadId(null);
    setSelectedCitationId(null);
    setChatError(null);
    setActiveSection("chat");
    setMobilePane("chat");
    setInputFocusKey((prev) => prev + 1);
  }

  function handleSelectThread(threadId: string) {
    const target = threads.find((thread) => thread.id === threadId);
    if (!target) return;
    setActiveThreadId(threadId);
    setSelectedCitationId(getFirstCitation(target.messages)?.id ?? null);
    setActiveSection("chat");
    setMobilePane("chat");
  }

  function handleDeleteThread(threadId: string) {
    clearThreadTimer(threadId);
    requestSeqRef.current.delete(threadId);
    setRespondingThreadId((prev) => (prev === threadId ? null : prev));
    setChatError((prev) => (prev?.threadId === threadId ? null : prev));

    const remaining = threads.filter((thread) => thread.id !== threadId);
    setThreads(remaining);

    if (activeThreadId === threadId) {
      const nextThread = remaining[0] ?? null;
      setActiveThreadId(nextThread?.id ?? null);
      setSelectedCitationId(
        nextThread ? (getFirstCitation(nextThread.messages)?.id ?? null) : null,
      );
    }
  }

  function handleLoadSampleThread() {
    const defaultSample = INITIAL_CONVERSATION_THREADS[0];
    if (!defaultSample) return;

    const existing = threads.find((thread) => thread.id === defaultSample.id);
    if (!existing) {
      setThreads((prev) => [defaultSample, ...prev]);
    }
    setActiveThreadId(defaultSample.id);
    setSelectedCitationId(getFirstCitation(defaultSample.messages)?.id ?? null);
    setChatError(null);
    setActiveSection("chat");
    setMobilePane("chat");
  }

  async function resolveAssistantReply(
    targetThreadId: string,
    question: string,
    priorMessages: ChatMessage[],
    seq: number,
  ) {
    try {
      if (typeof navigator !== "undefined" && navigator.onLine === false) {
        throw new Error(
          "You appear to be offline. Reconnect and retry your question.",
        );
      }

      const stamp = buildTimestampMeta();
      const reply = onGenerateResponse
        ? await onGenerateResponse(question, priorMessages)
        : buildMockAssistantResponse(
            question,
            stamp.display,
            priorMessages,
            stamp.iso,
          );

      if (requestSeqRef.current.get(targetThreadId) !== seq) {
        return;
      }

      setThreads((prev) =>
        prev.map((thread) =>
          thread.id === targetThreadId
            ? {
                ...thread,
                updatedAt: reply.createdAt,
                messages: [...thread.messages, reply],
              }
            : thread,
        ),
      );
      setRespondingThreadId((prev) => (prev === targetThreadId ? null : prev));

      if (
        activeThreadIdRef.current === targetThreadId &&
        reply.citations &&
        reply.citations.length > 0
      ) {
        setSelectedCitationId(reply.citations[0].id);
      }
    } catch (err) {
      if (requestSeqRef.current.get(targetThreadId) !== seq) {
        return;
      }

      const message =
        err instanceof Error && err.message
          ? err.message
          : "Something went wrong while querying ChronoGraph.";

      setRespondingThreadId((prev) => (prev === targetThreadId ? null : prev));
      setChatError({
        threadId: targetThreadId,
        message,
        failedQuestion: question,
      });
    }
  }

  function scheduleAssistantReply(
    targetThreadId: string,
    question: string,
    priorMessages: ChatMessage[],
  ) {
    clearThreadTimer(targetThreadId);
    const nextSeq = (requestSeqRef.current.get(targetThreadId) ?? 0) + 1;
    requestSeqRef.current.set(targetThreadId, nextSeq);

    setChatError((prev) => (prev?.threadId === targetThreadId ? null : prev));
    setRespondingThreadId(targetThreadId);

    const timer = window.setTimeout(() => {
      pendingTimersRef.current.delete(targetThreadId);
      void resolveAssistantReply(targetThreadId, question, priorMessages, nextSeq);
    }, responseDelayMs);

    pendingTimersRef.current.set(targetThreadId, timer);
  }

  function dispatchQuestion(
    rawQuestion: string,
    options?: { forceNewThread?: boolean; topic?: string },
  ) {
    const question = rawQuestion.trim();
    if (!question) return;

    const stamp = buildTimestampMeta();
    const userMessage: ChatMessage = {
      id: `msg-user-${Date.now()}`,
      role: "user",
      content: question,
      createdAt: stamp.display,
      isoTimestamp: stamp.iso,
    };

    const shouldCreateThread = options?.forceNewThread || !activeThreadId;

    if (shouldCreateThread) {
      const newThreadId = `conv-${Date.now()}`;
      const newThread: ConversationThread = {
        id: newThreadId,
        title: buildThreadTitle(question),
        topic: options?.topic ?? "Timeline Query",
        updatedAt: stamp.display,
        messages: [userMessage],
      };

      setThreads((prev) => [newThread, ...prev]);
      setActiveThreadId(newThreadId);
      setSelectedCitationId(null);
      setActiveSection("chat");
      setMobilePane("chat");
      scheduleAssistantReply(newThreadId, question, [userMessage]);
      return;
    }

    const targetThreadId = activeThreadId;
    if (!targetThreadId || respondingThreadId === targetThreadId) return;

    const existingMessages =
      threads.find((thread) => thread.id === targetThreadId)?.messages ?? [];
    const updatedMessages = [...existingMessages, userMessage];

    setThreads((prev) =>
      prev.map((thread) =>
        thread.id === targetThreadId
          ? {
              ...thread,
              updatedAt: stamp.display,
              messages: updatedMessages,
            }
          : thread,
      ),
    );
    setActiveSection("chat");
    setMobilePane("chat");
    scheduleAssistantReply(targetThreadId, question, updatedMessages);
  }

  function handleRetryError() {
    if (!activeThreadError || !activeThreadId) return;
    const thread = threads.find((item) => item.id === activeThreadId);
    if (!thread) return;

    scheduleAssistantReply(
      activeThreadId,
      activeThreadError.failedQuestion,
      thread.messages,
    );
  }

  function handleSubmitQuestion(rawQuestion: string) {
    dispatchQuestion(rawQuestion);
  }

  function handleAskFromSources(question: string) {
    dispatchQuestion(question, {
      forceNewThread: true,
      topic: "Source Inquiry",
    });
  }

  return (
    <div className="flex h-dvh w-full overflow-hidden bg-background text-foreground">
      <Sidebar
        activeSection={activeSection}
        onSelectSection={(section) => {
          setActiveSection(section);
          if (section === "chat") {
            setMobilePane("chat");
          }
        }}
        threads={threads}
        activeThreadId={activeThreadId}
        onSelectThread={handleSelectThread}
        onNewChat={handleNewChat}
        onDeleteThread={handleDeleteThread}
        isCollapsed={isSidebarCollapsed}
        onToggleCollapse={() => setIsSidebarCollapsed((prev) => !prev)}
        isMobileOpen={isMobileSidebarOpen}
        onCloseMobile={() => setIsMobileSidebarOpen(false)}
      />

      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        <AppHeader
          activeSection={activeSection}
          activeThreadTitle={activeThread?.title ?? "New Timeline Chat"}
          isMobileSidebarOpen={isMobileSidebarOpen}
          onOpenMobileSidebar={() => setIsMobileSidebarOpen(true)}
          onNewChat={handleNewChat}
        />

        <main className="mx-auto flex min-h-0 w-full max-w-7xl flex-1 flex-col gap-3 px-3 py-3 sm:gap-4 sm:px-6 sm:py-5">
          {activeSection === "chat" && (
            <>
              <div
                role="tablist"
                aria-label="Workspace view"
                className="grid shrink-0 grid-cols-2 gap-1 rounded-xl border border-border bg-surface p-1 lg:hidden"
              >
                <button
                  type="button"
                  role="tab"
                  aria-selected={mobilePane === "chat"}
                  onClick={() => setMobilePane("chat")}
                  className={`cursor-pointer rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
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
                  className={`cursor-pointer rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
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
                    threadTitle={activeThread?.title ?? "New Timeline Chat"}
                    messages={activeMessages}
                    isResponding={isActiveThreadResponding}
                    error={activeThreadError}
                    inputFocusKey={inputFocusKey}
                    selectedCitationId={selectedCitation?.id ?? null}
                    onSelectCitation={handleSelectCitation}
                    onSubmitQuestion={handleSubmitQuestion}
                    onNewChat={handleNewChat}
                    onLoadSampleThread={handleLoadSampleThread}
                    onRetryError={handleRetryError}
                    onDismissError={() => setChatError(null)}
                  />
                </div>
                <div
                  className={`${mobilePane === "context" ? "flex" : "hidden"} min-h-0 flex-col lg:col-span-4 lg:flex`}
                >
                  <GraphContextPanel
                    selectedCitation={selectedCitation}
                    graphDataset={activeGraphDataset}
                    timelineDataset={activeTimelineDataset}
                    threadCitations={activeThreadCitations}
                    onSelectCitation={(citation) =>
                      setSelectedCitationId(citation.id)
                    }
                    onSelectCitationId={handleSelectCitationById}
                    onClearCitation={handleClearCitation}
                    onExpandGraph={() => setActiveSection("graph")}
                    onExpandTimeline={() => setActiveSection("timeline")}
                  />
                </div>
              </div>
            </>
          )}

          {activeSection === "graph" && (
            <GraphContextPanel
              selectedCitation={selectedCitation}
              graphDataset={activeGraphDataset}
              timelineDataset={activeTimelineDataset}
              threadCitations={activeThreadCitations}
              onSelectCitation={(citation) =>
                setSelectedCitationId(citation.id)
              }
              onSelectCitationId={handleSelectCitationById}
              onClearCitation={handleClearCitation}
              expanded
              initialTab="graph"
              onBackToChat={() => setActiveSection("chat")}
            />
          )}

          {activeSection === "timeline" && (
            <GraphContextPanel
              selectedCitation={selectedCitation}
              graphDataset={activeGraphDataset}
              timelineDataset={activeTimelineDataset}
              threadCitations={activeThreadCitations}
              onSelectCitation={(citation) =>
                setSelectedCitationId(citation.id)
              }
              onSelectCitationId={handleSelectCitationById}
              onClearCitation={handleClearCitation}
              expanded
              initialTab="timeline"
              onBackToChat={() => setActiveSection("chat")}
            />
          )}

          {activeSection === "sources" && (
            <SourcesView
              onAskSourceQuestion={handleAskFromSources}
              onBackToChat={() => setActiveSection("chat")}
            />
          )}
        </main>
      </div>
    </div>
  );
}
