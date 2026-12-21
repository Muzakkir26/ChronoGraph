"use client";

import { Handle, Position, type NodeProps } from "@xyflow/react";
import type { TechnologyFlowNode, TechnologyStatus } from "@/data/types";

const STATUS_STYLE: Record<
  TechnologyStatus,
  {
    label: string;
    badgeClass: string;
    cardBorderClass: string;
    topStripeClass: string;
  }
> = {
  adopted: {
    label: "Adopted",
    badgeClass: "bg-success-soft text-success border-success/35",
    cardBorderClass: "border-success/55 hover:border-success",
    topStripeClass: "bg-success",
  },
  replaced: {
    label: "Replaced",
    badgeClass: "bg-warning-soft text-warning border-warning/35",
    cardBorderClass: "border-warning/55 hover:border-warning",
    topStripeClass: "bg-warning",
  },
  evaluated: {
    label: "Evaluated",
    badgeClass: "bg-surface-muted text-muted-foreground border-border",
    cardBorderClass: "border-border hover:border-tech-accent",
    topStripeClass: "bg-muted-foreground/60",
  },
  active: {
    label: "Active",
    badgeClass: "bg-tech-soft text-tech-accent border-tech-border/60",
    cardBorderClass: "border-tech-border/80 hover:border-tech-accent",
    topStripeClass: "bg-tech-accent",
  },
};

/**
 * Custom React Flow node representing a Technology entity with status-coded technical card styling.
 */
export function TechnologyNode({
  data,
  selected,
}: NodeProps<TechnologyFlowNode>) {
  const statusMeta = STATUS_STYLE[data.status];

  return (
    <div
      data-testid={`technology-node-${data.label}`}
      data-entity-type="Technology"
      data-tech-status={data.status}
      className={`min-w-[192px] overflow-hidden rounded-lg border-2 bg-surface-elevated text-left transition-all ${
        selected
          ? "border-tech-accent ring-2 ring-tech-accent/35 shadow-md"
          : `${statusMeta.cardBorderClass} shadow-xs`
      }`}
    >
      <div aria-hidden="true" className={`h-1 w-full ${statusMeta.topStripeClass}`} />

      <Handle
        type="target"
        position={Position.Left}
        className="!h-2.5 !w-2.5 !rounded-xs !border-2 !border-surface !bg-tech-accent"
      />

      <div className="flex items-start gap-2.5 px-3 py-2.5">
        <div
          aria-hidden="true"
          className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-tech-border bg-tech-soft text-tech-accent"
        >
          <svg
            viewBox="0 0 20 20"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.65"
            className="h-4 w-4"
          >
            <rect x="4" y="4" width="12" height="5" rx="1.5" />
            <rect x="4" y="11" width="12" height="5" rx="1.5" />
            <circle cx="7" cy="6.5" r="0.75" fill="currentColor" />
            <circle cx="7" cy="13.5" r="0.75" fill="currentColor" />
          </svg>
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-center justify-between gap-1.5">
            <span className="font-mono text-[10px] font-semibold text-tech-accent">
              :Technology
            </span>
            <span
              className={`rounded-md border px-1.5 py-0.5 text-[10px] font-semibold ${statusMeta.badgeClass}`}
            >
              {statusMeta.label}
            </span>
          </div>

          <p className="mt-1 truncate text-xs font-bold tracking-tight text-foreground">
            {data.label}
          </p>
          <p className="truncate text-[11px] text-muted-foreground">
            {data.category}
          </p>
        </div>
      </div>

      <Handle
        type="source"
        position={Position.Right}
        className="!h-2.5 !w-2.5 !rounded-xs !border-2 !border-surface !bg-tech-accent"
      />
    </div>
  );
}
