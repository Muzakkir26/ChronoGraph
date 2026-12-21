"use client";

import { Handle, Position, type NodeProps } from "@xyflow/react";
import type { PersonFlowNode } from "@/data/types";

function getInitials(label: string): string {
  const parts = label
    .split(/[_\s-]+/)
    .map((part) => part.trim())
    .filter(Boolean);

  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
  }
  return label.slice(0, 2).toUpperCase();
}

/**
 * Custom React Flow node representing a Person entity with violet pill styling and avatar badge.
 */
export function PersonNode({ data, selected }: NodeProps<PersonFlowNode>) {
  return (
    <div
      data-testid={`person-node-${data.label}`}
      data-entity-type="Person"
      className={`min-w-[186px] rounded-full border-2 bg-gradient-to-r from-person-soft/70 via-surface-elevated to-surface-elevated px-3 py-2 text-left transition-all ${
        selected
          ? "border-person-accent ring-2 ring-person-accent/35 shadow-md"
          : "border-person-border/85 shadow-xs hover:border-person-accent"
      }`}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!h-2.5 !w-2.5 !rounded-full !border-2 !border-surface !bg-person-accent"
      />

      <div className="flex items-center gap-2.5 pr-1">
        <div
          aria-hidden="true"
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border-2 border-person-border bg-person-soft text-xs font-bold text-person-accent shadow-2xs"
        >
          {getInitials(data.label)}
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-1.5">
            <span className="inline-flex items-center gap-1 rounded-full bg-person-soft px-2 py-0.5 font-mono text-[10px] font-semibold text-person-accent">
              <svg
                aria-hidden="true"
                viewBox="0 0 16 16"
                fill="currentColor"
                className="h-2.5 w-2.5"
              >
                <path d="M8 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm-5 6a5 5 0 0 1 10 0 .5.5 0 0 1-.5.5h-9A.5.5 0 0 1 3 14Z" />
              </svg>
              :Person
            </span>
          </div>

          <p className="mt-0.5 truncate text-xs font-semibold tracking-tight text-foreground">
            {data.label}
          </p>
          <p className="truncate text-[11px] text-muted-foreground">
            {data.role}
          </p>
        </div>
      </div>

      <Handle
        type="source"
        position={Position.Right}
        className="!h-2.5 !w-2.5 !rounded-full !border-2 !border-surface !bg-person-accent"
      />
    </div>
  );
}
