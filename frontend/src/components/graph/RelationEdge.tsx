"use client";

import {
  BaseEdge,
  EdgeLabelRenderer,
  getSmoothStepPath,
  type EdgeProps,
} from "@xyflow/react";
import type { ChronoGraphEdge, GraphRelationSentiment } from "@/data/types";

const SENTIMENT_STYLES: Record<
  GraphRelationSentiment,
  { badgeClass: string; selectedBadgeClass: string }
> = {
  positive: {
    badgeClass:
      "border-success/40 bg-success-soft text-success hover:border-success",
    selectedBadgeClass:
      "border-success bg-success text-white shadow-sm ring-2 ring-success/30",
  },
  negative: {
    badgeClass:
      "border-warning/45 bg-warning-soft text-warning hover:border-warning",
    selectedBadgeClass:
      "border-warning bg-warning text-white shadow-sm ring-2 ring-warning/30",
  },
  neutral: {
    badgeClass:
      "border-border bg-surface-elevated text-muted-foreground hover:border-accent/60 hover:text-foreground",
    selectedBadgeClass:
      "border-accent bg-accent text-accent-foreground shadow-sm ring-2 ring-accent/30",
  },
};

/**
 * Custom directional relationship edge with styled SVG arrow and interactive label badge.
 */
export function RelationEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
  style,
  markerEnd,
  selected,
}: EdgeProps<ChronoGraphEdge>) {
  const [edgePath, labelX, labelY] = getSmoothStepPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
    borderRadius: 12,
  });

  const relation = data?.relation ?? "RELATED_TO";
  const dateLabel = data?.dateLabel;
  const sentiment = data?.sentiment ?? "neutral";
  const palette = SENTIMENT_STYLES[sentiment];
  const offsetY = data?.labelOffsetY ?? 0;

  return (
    <>
      <BaseEdge
        id={id}
        path={edgePath}
        markerEnd={markerEnd}
        interactionWidth={24}
        style={{
          ...style,
          strokeWidth: selected ? 2.6 : (style?.strokeWidth ?? 1.85),
        }}
      />

      <EdgeLabelRenderer>
        <div
          data-testid={`edge-label-${id}`}
          data-relation={relation}
          style={{
            position: "absolute",
            transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY + offsetY}px)`,
            pointerEvents: "all",
          }}
          className="nopan nodrag"
        >
          <span
            className={`inline-flex cursor-pointer items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[10px] font-semibold tracking-tight whitespace-nowrap transition-all ${
              selected ? palette.selectedBadgeClass : palette.badgeClass
            }`}
          >
            <span>{relation}</span>
            {dateLabel && (
              <span className="opacity-75">· {dateLabel}</span>
            )}
          </span>
        </div>
      </EdgeLabelRenderer>
    </>
  );
}
