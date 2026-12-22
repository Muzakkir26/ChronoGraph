"use client";

import { useMemo, useState } from "react";
import { SOURCE_BADGE_META } from "@/data/sampleConversation";
import {
  DEFAULT_TIMELINE_DATASET,
  sortTimelineEvents,
} from "@/data/timelineData";
import type {
  TimelineDataset,
  TimelineEventAction,
} from "@/data/types";

interface DecisionTimelineProps {
  dataset?: TimelineDataset;
  selectedCitationId?: string | null;
  onSelectCitationId?: (citationId: string) => void;
  expanded?: boolean;
}

const ACTION_BADGE_STYLE: Record<TimelineEventAction, string> = {
  ADVOCATED_FOR: "border-success/35 bg-success-soft text-success",
  ADOPTED: "border-tech-border/60 bg-tech-soft text-tech-accent",
  ARGUED_AGAINST: "border-warning/40 bg-warning-soft text-warning",
  REPLACED: "border-warning/40 bg-warning-soft text-warning",
  EVALUATED: "border-border bg-surface-muted text-muted-foreground",
};

/**
 * Interactive chronological timeline displaying engineering decisions, people, and technologies.
 */
export function DecisionTimeline({
  dataset = DEFAULT_TIMELINE_DATASET,
  selectedCitationId = null,
  onSelectCitationId,
  expanded = false,
}: DecisionTimelineProps) {
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc");
  const [selectedTech, setSelectedTech] = useState<string>("all");
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);

  const availableTechnologies = useMemo(() => {
    const seen = new Set<string>();
    for (const event of dataset.events) {
      for (const tech of event.technologies) {
        seen.add(tech);
      }
    }
    return Array.from(seen);
  }, [dataset.events]);

  const effectiveTech =
    selectedTech === "all" || availableTechnologies.includes(selectedTech)
      ? selectedTech
      : "all";

  const visibleEvents = useMemo(() => {
    const sorted = sortTimelineEvents(dataset.events, sortOrder);
    if (effectiveTech === "all") return sorted;
    return sorted.filter((event) =>
      event.technologies.includes(effectiveTech),
    );
  }, [dataset.events, sortOrder, effectiveTech]);

  const activeEventId =
    selectedEventId && visibleEvents.some((e) => e.id === selectedEventId)
      ? selectedEventId
      : (visibleEvents.find(
          (event) =>
            selectedCitationId !== null &&
            event.citationId === selectedCitationId,
        )?.id ?? null);

  return (
    <section
      aria-label="Engineering Decision Timeline"
      className="flex flex-col overflow-hidden rounded-xl border border-border bg-surface-muted/30"
    >
      <div className="flex flex-col gap-2.5 border-b border-border bg-surface px-3.5 py-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="truncate text-xs font-semibold text-foreground sm:text-sm">
                {dataset.title}
              </h3>
              <span className="rounded-full border border-border bg-surface-muted px-2 py-0.5 font-mono text-[10px] tabular-nums text-muted-foreground">
                {visibleEvents.length} events
              </span>
            </div>
            <p className="truncate text-[11px] text-muted-foreground">
              {dataset.subtitle}
            </p>
          </div>

          <button
            type="button"
            onClick={() =>
              setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"))
            }
            aria-label={
              sortOrder === "asc"
                ? "Sort newest first"
                : "Sort oldest first"
            }
            className="inline-flex shrink-0 cursor-pointer items-center gap-1.5 rounded-lg border border-border bg-surface-muted px-2.5 py-1 text-[11px] font-medium text-foreground transition-colors hover:border-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
          >
            <span>
              {sortOrder === "asc" ? "Oldest First" : "Newest First"}
            </span>
            <span aria-hidden="true" className="font-mono text-accent">
              {sortOrder === "asc" ? "↑" : "↓"}
            </span>
          </button>
        </div>

        <div
          role="group"
          aria-label="Filter timeline by technology"
          className="flex flex-wrap items-center gap-1.5"
        >
          <button
            type="button"
            aria-pressed={effectiveTech === "all"}
            onClick={() => setSelectedTech("all")}
            className={`cursor-pointer rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
              effectiveTech === "all"
                ? "border-accent bg-accent-soft text-accent"
                : "border-border bg-surface-muted/60 text-muted-foreground hover:text-foreground"
            }`}
          >
            All Tech
          </button>

          {availableTechnologies.map((tech) => {
            const active = effectiveTech === tech;
            return (
              <button
                key={tech}
                type="button"
                aria-pressed={active}
                onClick={() => setSelectedTech(tech)}
                className={`cursor-pointer rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
                  active
                    ? "border-tech-accent bg-tech-soft text-tech-accent"
                    : "border-border bg-surface-muted/60 text-muted-foreground hover:text-foreground"
                }`}
              >
                {tech}
              </button>
            );
          })}
        </div>
      </div>

      <div
        className={`chat-scrollbar overflow-y-auto p-3.5 sm:p-4 ${
          expanded ? "max-h-[520px]" : "max-h-[380px]"
        }`}
      >
        <ol
          aria-label="Chronological decision events"
          className="relative space-y-3.5 border-l-2 border-border pl-4 sm:pl-5"
        >
          {visibleEvents.map((item) => {
            const isSelected = activeEventId === item.id;
            const sourceMeta = SOURCE_BADGE_META[item.source];

            return (
              <li
                key={item.id}
                data-testid={`timeline-event-${item.id}`}
                className="relative"
              >
                <span
                  aria-hidden="true"
                  className={`absolute -left-[23px] top-4 h-3 w-3 rounded-full border-2 border-surface sm:-left-[27px] ${
                    isSelected ? "bg-accent ring-4 ring-accent/20" : "bg-accent/70"
                  }`}
                />

                <button
                  type="button"
                  onClick={() => {
                    setSelectedEventId(item.id);
                    if (item.citationId && onSelectCitationId) {
                      onSelectCitationId(item.citationId);
                    }
                  }}
                  aria-pressed={isSelected}
                  className={`w-full cursor-pointer rounded-xl border bg-surface p-3.5 text-left transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
                    isSelected
                      ? "border-accent ring-2 ring-accent/20 shadow-sm"
                      : "border-border hover:border-accent/50"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <time
                        dateTime={item.date}
                        className="rounded-md bg-accent-soft px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-accent"
                      >
                        {item.displayDate}
                      </time>
                      <span className="rounded-full border border-person-border/70 bg-person-soft px-2 py-0.5 text-[11px] font-semibold text-person-accent">
                        {item.person}
                      </span>
                      <span
                        className={`rounded-full border px-2 py-0.5 font-mono text-[10px] font-semibold ${ACTION_BADGE_STYLE[item.relation]}`}
                      >
                        {item.relation}
                      </span>
                    </div>

                    <span
                      className={`rounded-full border px-2 py-0.5 text-[10px] font-medium ${sourceMeta.badgeClass}`}
                    >
                      {item.sourceLabel}
                    </span>
                  </div>

                  <p className="mt-2 text-xs leading-5 text-foreground sm:text-sm sm:leading-6">
                    {item.event}
                  </p>

                  <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-border/70 pt-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {item.technologies.map((tech) => (
                        <span
                          key={tech}
                          className="rounded-md border border-tech-border/70 bg-tech-soft px-2 py-0.5 font-mono text-[10px] font-semibold text-tech-accent"
                        >
                          {tech}
                        </span>
                      ))}
                    </div>

                    <span className="text-[11px] text-muted-foreground">
                      {item.personRole}
                    </span>
                  </div>
                </button>
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}
