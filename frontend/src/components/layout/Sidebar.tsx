"use client";

import { useEffect, type ReactNode } from "react";
import type { ConversationThread, NavSectionId } from "@/data/types";
import { BrandLogo } from "./BrandLogo";

interface SidebarProps {
  activeSection: NavSectionId;
  onSelectSection: (section: NavSectionId) => void;
  threads: ConversationThread[];
  activeThreadId: string | null;
  onSelectThread: (threadId: string) => void;
  onNewChat: () => void;
  onDeleteThread: (threadId: string) => void;
  isCollapsed: boolean;
  onToggleCollapse: () => void;
  isMobileOpen: boolean;
  onCloseMobile: () => void;
}

interface NavItemConfig {
  id: NavSectionId;
  label: string;
  hint: string;
  icon: ReactNode;
}

const NAV_ITEMS: NavItemConfig[] = [
  {
    id: "chat",
    label: "Timeline Chat",
    hint: "Ask & explore history",
    icon: (
      <svg
        aria-hidden="true"
        viewBox="0 0 20 20"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.6"
        className="h-4 w-4 shrink-0"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          d="M4 5.5A2.5 2.5 0 0 1 6.5 3h7A2.5 2.5 0 0 1 16 5.5v5A2.5 2.5 0 0 1 13.5 13H9l-3.5 3v-3H6.5A2.5 2.5 0 0 1 4 10.5v-5Z"
        />
      </svg>
    ),
  },
  {
    id: "graph",
    label: "Knowledge Graph",
    hint: "Entities & citations",
    icon: (
      <svg
        aria-hidden="true"
        viewBox="0 0 20 20"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.6"
        className="h-4 w-4 shrink-0"
      >
        <circle cx="5" cy="14" r="2" />
        <circle cx="10" cy="5" r="2" />
        <circle cx="15" cy="13" r="2" />
        <path strokeLinecap="round" d="m6.4 12.4 2.3-5.6M11.6 6.8l2.2 4.3" />
      </svg>
    ),
  },
  {
    id: "timeline",
    label: "Decision Timeline",
    hint: "Chronological events",
    icon: (
      <svg
        aria-hidden="true"
        viewBox="0 0 20 20"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.6"
        className="h-4 w-4 shrink-0"
      >
        <circle cx="10" cy="10" r="6.5" />
        <path strokeLinecap="round" strokeLinejoin="round" d="M10 6.5V10l2.5 1.5" />
      </svg>
    ),
  },
  {
    id: "sources",
    label: "Data Sources",
    hint: "Slack · GitHub · Jira",
    icon: (
      <svg
        aria-hidden="true"
        viewBox="0 0 20 20"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.6"
        className="h-4 w-4 shrink-0"
      >
        <ellipse cx="10" cy="5.5" rx="6" ry="2.5" />
        <path d="M4 5.5v4.5c0 1.38 2.69 2.5 6 2.5s6-1.12 6-2.5V5.5" />
        <path d="M4 10v4.5C4 15.88 6.69 17 10 17s6-1.12 6-2.5V10" />
      </svg>
    ),
  },
];

/**
 * Primary navigation sidebar with branding, New Chat action, section links, and conversation history.
 */
export function Sidebar({
  activeSection,
  onSelectSection,
  threads,
  activeThreadId,
  onSelectThread,
  onNewChat,
  onDeleteThread,
  isCollapsed,
  onToggleCollapse,
  isMobileOpen,
  onCloseMobile,
}: SidebarProps) {
  useEffect(() => {
    if (!isMobileOpen) return;

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onCloseMobile();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isMobileOpen, onCloseMobile]);

  function handleNavClick(section: NavSectionId) {
    onSelectSection(section);
    onCloseMobile();
  }

  function handleNewChatClick() {
    onNewChat();
    onCloseMobile();
  }

  function handleThreadClick(threadId: string) {
    onSelectThread(threadId);
    onCloseMobile();
  }

  return (
    <>
      {isMobileOpen && (
        <div
          aria-hidden="true"
          onClick={onCloseMobile}
          className="fixed inset-0 z-30 bg-slate-950/50 backdrop-blur-[2px] lg:hidden"
        />
      )}

      <aside
        id="primary-sidebar"
        aria-label="Primary Sidebar"
        className={`fixed inset-y-0 left-0 z-40 flex flex-col border-r border-border bg-surface transition-all duration-200 lg:static lg:z-auto ${
          isMobileOpen
            ? "translate-x-0 shadow-xl lg:shadow-none"
            : "-translate-x-full lg:translate-x-0"
        } ${isCollapsed ? "w-72 lg:w-[74px]" : "w-72"}`}
      >
        <div
          className={`flex shrink-0 items-center border-b border-border px-3.5 py-3 ${
            isCollapsed ? "justify-between lg:justify-center" : "justify-between"
          }`}
        >
          <div
            className={`flex items-center gap-2.5 ${
              isCollapsed ? "lg:hidden" : ""
            }`}
          >
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-accent text-accent-foreground shadow-sm">
              <BrandLogo />
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold tracking-tight text-foreground">
                ChronoGraph
              </p>
              <p className="truncate text-[11px] text-muted-foreground">
                Temporal GraphRAG
              </p>
            </div>
          </div>

          {isCollapsed && (
            <button
              type="button"
              onClick={onToggleCollapse}
              title="Expand sidebar"
              aria-label="Expand sidebar"
              className="hidden h-9 w-9 cursor-pointer items-center justify-center rounded-xl bg-accent text-accent-foreground shadow-sm transition-opacity hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-surface lg:flex"
            >
              <BrandLogo />
            </button>
          )}

          {!isCollapsed && (
            <button
              type="button"
              onClick={onToggleCollapse}
              title="Collapse sidebar"
              aria-label="Collapse sidebar"
              className="hidden h-8 w-8 cursor-pointer items-center justify-center rounded-lg border border-border bg-surface-muted/60 text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent lg:flex"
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
                  d="M12.5 5 7.5 10l5 5"
                />
              </svg>
            </button>
          )}

          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close navigation menu"
            className="flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg border border-border bg-surface-muted/60 text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent lg:hidden"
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
                d="m5 5 10 10M15 5 5 15"
              />
            </svg>
          </button>
        </div>

        <div className="shrink-0 p-3">
          <button
            type="button"
            onClick={handleNewChatClick}
            title="New Chat"
            aria-label="Start a new chat"
            className={`flex w-full cursor-pointer items-center justify-center gap-2 rounded-xl bg-accent px-3 py-2.5 text-xs font-semibold text-accent-foreground shadow-sm transition-opacity hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-surface ${
              isCollapsed ? "lg:px-0" : ""
            }`}
          >
            <svg
              aria-hidden="true"
              viewBox="0 0 20 20"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              className="h-4 w-4 shrink-0"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M10 4.5v11M4.5 10h11"
              />
            </svg>
            <span className={isCollapsed ? "lg:hidden" : ""}>New Chat</span>
          </button>
        </div>

        <nav aria-label="Workspace navigation" className="shrink-0 px-3 pb-2">
          <p
            className={`mb-1.5 px-2 text-[11px] font-medium uppercase tracking-wider text-muted-foreground ${
              isCollapsed ? "lg:hidden" : ""
            }`}
          >
            Navigation
          </p>
          <ul className="space-y-1">
            {NAV_ITEMS.map((item) => {
              const isActive = activeSection === item.id;
              return (
                <li key={item.id}>
                  <button
                    type="button"
                    onClick={() => handleNavClick(item.id)}
                    title={item.label}
                    aria-label={item.label}
                    aria-current={isActive ? "page" : undefined}
                    className={`flex w-full cursor-pointer items-center gap-2.5 rounded-xl border px-2.5 py-2 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
                      isCollapsed ? "lg:justify-center lg:px-0" : ""
                    } ${
                      isActive
                        ? "border-accent/30 bg-accent-soft text-accent"
                        : "border-transparent text-muted-foreground hover:bg-surface-muted/70 hover:text-foreground"
                    }`}
                  >
                    {item.icon}
                    <div
                      className={`min-w-0 flex-1 ${
                        isCollapsed ? "lg:hidden" : ""
                      }`}
                    >
                      <p className="truncate text-xs font-semibold">
                        {item.label}
                      </p>
                      <p className="truncate text-[11px] opacity-80">
                        {item.hint}
                      </p>
                    </div>
                  </button>
                </li>
              );
            })}
          </ul>
        </nav>

        <div
          className={`flex min-h-0 flex-1 flex-col border-t border-border px-3 pt-3 ${
            isCollapsed ? "lg:hidden" : ""
          }`}
        >
          <div className="mb-2 flex items-center justify-between px-2">
            <p className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
              Conversation History
            </p>
            <span className="rounded-full bg-surface-muted px-2 py-0.5 font-mono text-[10px] tabular-nums text-muted-foreground">
              {threads.length}
            </span>
          </div>

          {threads.length === 0 ? (
            <div className="rounded-xl border border-dashed border-border bg-surface-muted/30 p-3.5 text-xs leading-5 text-muted-foreground">
              No saved conversations yet. Ask a question to create your first
              timeline thread.
            </div>
          ) : (
            <ul className="chat-scrollbar flex-1 space-y-1.5 overflow-y-auto pb-3">
              {threads.map((thread) => {
                const isSelected =
                  activeSection === "chat" && activeThreadId === thread.id;

                return (
                  <li key={thread.id} className="group relative">
                    <button
                      type="button"
                      onClick={() => handleThreadClick(thread.id)}
                      aria-current={isSelected ? "true" : undefined}
                      className={`w-full cursor-pointer rounded-xl border px-3 py-2.5 pr-9 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
                        isSelected
                          ? "border-accent/40 bg-surface-muted text-foreground"
                          : "border-transparent text-muted-foreground hover:border-border hover:bg-surface-muted/50 hover:text-foreground"
                      }`}
                    >
                      <p className="truncate text-xs font-semibold text-foreground">
                        {thread.title}
                      </p>
                      <div className="mt-1 flex items-center justify-between gap-2 text-[11px] text-muted-foreground">
                        <span className="truncate font-medium text-accent">
                          {thread.topic}
                        </span>
                        <span className="shrink-0 font-mono tabular-nums">
                          {thread.updatedAt}
                        </span>
                      </div>
                    </button>

                    <button
                      type="button"
                      onClick={(event) => {
                        event.stopPropagation();
                        onDeleteThread(thread.id);
                      }}
                      title={`Remove ${thread.title}`}
                      aria-label={`Remove ${thread.title}`}
                      className="absolute top-2 right-2 flex h-7 w-7 cursor-pointer items-center justify-center rounded-md text-muted-foreground opacity-75 transition-opacity hover:bg-background hover:text-foreground focus-visible:opacity-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent lg:opacity-0 lg:group-hover:opacity-100"
                    >
                      <svg
                        aria-hidden="true"
                        viewBox="0 0 20 20"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.6"
                        className="h-3.5 w-3.5"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          d="m6 6 8 8M14 6l-8 8"
                        />
                      </svg>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        <div className="mt-auto shrink-0 border-t border-border p-3">
          {isCollapsed ? (
            <button
              type="button"
              onClick={onToggleCollapse}
              title="Expand sidebar"
              aria-label="Expand sidebar"
              className="hidden h-9 w-full cursor-pointer items-center justify-center rounded-xl border border-border bg-surface-muted/60 text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent lg:flex"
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
                  d="m7.5 5 5 5-5 5"
                />
              </svg>
            </button>
          ) : (
            <div className="rounded-xl border border-border bg-surface-muted/40 px-3 py-2.5">
              <div className="flex items-center justify-between text-[11px] font-medium text-foreground">
                <span>Engineering History</span>
                <span className="inline-flex items-center gap-1 text-success">
                  <span className="h-1.5 w-1.5 rounded-full bg-current" />
                  Ready
                </span>
              </div>
              <p className="mt-0.5 text-[11px] text-muted-foreground">
                Slack · GitHub · Jira · Neo4j
              </p>
            </div>
          )}
        </div>
      </aside>
    </>
  );
}
