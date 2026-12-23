"use client";

import { useMemo, useState } from "react";
import {
  Background,
  BackgroundVariant,
  Controls,
  MiniMap,
  ReactFlow,
  ReactFlowProvider,
  useEdgesState,
  useNodesState,
  useReactFlow,
  useViewport,
  type EdgeTypes,
  type NodeTypes,
} from "@xyflow/react";
import { DEFAULT_GRAPH_DATASET } from "@/data/graphData";
import type {
  ChronoGraphEdge,
  ChronoGraphNode,
  GraphDataset,
} from "@/data/types";
import { PersonNode } from "./PersonNode";
import { RelationEdge } from "./RelationEdge";
import { TechnologyNode } from "./TechnologyNode";

type EntityFilter = "all" | "person" | "technology";
type RelationFilter = "all" | "ADVOCATED_FOR" | "ARGUED_AGAINST";

interface KnowledgeGraphCanvasProps {
  dataset?: GraphDataset;
  expanded?: boolean;
  onSelectCitationId?: (citationId: string) => void;
  highlightedNodeId?: string | null;
}

const NODE_TYPES = {
  person: PersonNode,
  technology: TechnologyNode,
} as unknown as NodeTypes;

const EDGE_TYPES = {
  relation: RelationEdge,
} as unknown as EdgeTypes;

function applyGraphFilters(
  dataset: GraphDataset,
  entityFilter: EntityFilter,
  relationFilter: RelationFilter,
): { nodes: ChronoGraphNode[]; edges: ChronoGraphEdge[] } {
  let visibleEdges =
    relationFilter === "all"
      ? dataset.edges
      : dataset.edges.filter((edge) => edge.data?.relation === relationFilter);

  let visibleNodes =
    entityFilter === "all"
      ? dataset.nodes
      : dataset.nodes.filter((node) => node.type === entityFilter);

  if (relationFilter !== "all" && entityFilter === "all") {
    const connectedIds = new Set<string>();
    for (const edge of visibleEdges) {
      connectedIds.add(edge.source);
      connectedIds.add(edge.target);
    }
    visibleNodes = visibleNodes.filter((node) => connectedIds.has(node.id));
  }

  const visibleNodeIds = new Set(visibleNodes.map((node) => node.id));
  visibleEdges = visibleEdges.filter(
    (edge) => visibleNodeIds.has(edge.source) && visibleNodeIds.has(edge.target),
  );

  return { nodes: visibleNodes, edges: visibleEdges };
}

function InnerKnowledgeGraphCanvas({
  dataset = DEFAULT_GRAPH_DATASET,
  expanded = false,
  onSelectCitationId,
  highlightedNodeId = null,
}: KnowledgeGraphCanvasProps) {
  const [entityFilter, setEntityFilter] = useState<EntityFilter>("all");
  const [relationFilter, setRelationFilter] = useState<RelationFilter>("all");
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(
    highlightedNodeId,
  );
  const [selectedEdgeId, setSelectedEdgeId] = useState<string | null>(null);
  const { fitView, zoomIn, zoomOut } = useReactFlow<
    ChronoGraphNode,
    ChronoGraphEdge
  >();
  const { zoom } = useViewport();

  const [nodes, setNodes, onNodesChange] = useNodesState<ChronoGraphNode>(
    dataset.nodes,
  );
  const [edges, setEdges, onEdgesChange] = useEdgesState<ChronoGraphEdge>(
    dataset.edges,
  );

  const peopleCount = useMemo(
    () => dataset.nodes.filter((node) => node.type === "person").length,
    [dataset.nodes],
  );
  const techCount = useMemo(
    () => dataset.nodes.filter((node) => node.type === "technology").length,
    [dataset.nodes],
  );

  const effectiveSelectedNodeId =
    selectedNodeId && nodes.some((node) => node.id === selectedNodeId)
      ? selectedNodeId
      : highlightedNodeId && nodes.some((node) => node.id === highlightedNodeId)
        ? highlightedNodeId
        : null;

  const selectedNode = useMemo(
    () => nodes.find((node) => node.id === effectiveSelectedNodeId) ?? null,
    [nodes, effectiveSelectedNodeId],
  );

  const selectedEdge = useMemo(
    () => edges.find((edge) => edge.id === selectedEdgeId) ?? null,
    [edges, selectedEdgeId],
  );

  const selectedEdgeEndpoints = useMemo(() => {
    if (!selectedEdge) return null;
    const sourceNode = dataset.nodes.find((n) => n.id === selectedEdge.source);
    const targetNode = dataset.nodes.find((n) => n.id === selectedEdge.target);
    return {
      sourceLabel: sourceNode?.data.label ?? selectedEdge.source,
      targetLabel: targetNode?.data.label ?? selectedEdge.target,
    };
  }, [selectedEdge, dataset.nodes]);

  const selectedConnections = useMemo(() => {
    if (!selectedNode) return [];
    return dataset.edges
      .filter(
        (edge) =>
          edge.source === selectedNode.id || edge.target === selectedNode.id,
      )
      .map((edge) => {
        const isOutgoing = edge.source === selectedNode.id;
        const peerId = isOutgoing ? edge.target : edge.source;
        const peerNode = dataset.nodes.find((n) => n.id === peerId);
        return {
          id: edge.id,
          peerId,
          direction: isOutgoing ? "outgoing" : "incoming",
          relation: edge.data?.relation ?? "RELATED_TO",
          dateLabel: edge.data?.dateLabel,
          peerLabel: peerNode?.data.label ?? peerId,
          citationId: edge.data?.citationId,
        };
      });
  }, [selectedNode, dataset.edges, dataset.nodes]);

  function updateFilters(
    nextEntityFilter: EntityFilter,
    nextRelationFilter: RelationFilter,
  ) {
    const next = applyGraphFilters(
      dataset,
      nextEntityFilter,
      nextRelationFilter,
    );
    setEntityFilter(nextEntityFilter);
    setRelationFilter(nextRelationFilter);
    setNodes(next.nodes);
    setEdges(next.edges);

    if (
      selectedNodeId &&
      !next.nodes.some((node) => node.id === selectedNodeId)
    ) {
      setSelectedNodeId(null);
    }
    if (
      selectedEdgeId &&
      !next.edges.some((edge) => edge.id === selectedEdgeId)
    ) {
      setSelectedEdgeId(null);
    }
    void fitView({ padding: 0.18, duration: 200 });
  }

  function handleSelectNodeById(nodeId: string) {
    const targetNode = dataset.nodes.find((node) => node.id === nodeId);
    if (!targetNode) return;
    if (!nodes.some((node) => node.id === nodeId)) {
      updateFilters("all", "all");
    }
    setSelectedEdgeId(null);
    setSelectedNodeId(nodeId);
    if (targetNode.data.citationId && onSelectCitationId) {
      onSelectCitationId(targetNode.data.citationId);
    }
  }

  function handleZoomIn() {
    void zoomIn({ duration: 180 });
  }

  function handleZoomOut() {
    void zoomOut({ duration: 180 });
  }

  function handleFitView() {
    void fitView({ padding: 0.18, duration: 220 });
  }

  function handleResetGraph() {
    setEntityFilter("all");
    setRelationFilter("all");
    setSelectedNodeId(null);
    setSelectedEdgeId(null);
    setNodes(dataset.nodes);
    setEdges(dataset.edges);
    void fitView({ padding: 0.18, duration: 250 });
  }

  const zoomPercent = Math.round((Number.isFinite(zoom) ? zoom : 1) * 100);

  return (
    <section
      aria-label="Interactive Knowledge Graph"
      className="flex flex-col overflow-hidden rounded-xl border border-border bg-surface-muted/30"
    >
      <div className="flex flex-col gap-2.5 border-b border-border bg-surface px-3 py-2.5 sm:px-3.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="truncate text-xs font-semibold text-foreground">
                {dataset.title}
              </h3>
              <span className="rounded-full border border-border bg-surface-muted px-2 py-0.5 font-mono text-[10px] tabular-nums text-muted-foreground">
                {peopleCount} People · {techCount} Tech · {dataset.edges.length}{" "}
                Edges
              </span>
            </div>
            <p className="truncate text-[11px] text-muted-foreground">
              {dataset.subtitle}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <div
              role="group"
              aria-label="Graph zoom and view controls"
              className="inline-flex items-center rounded-lg border border-border bg-surface-muted p-0.5"
            >
              <button
                type="button"
                onClick={handleZoomOut}
                title="Zoom out"
                aria-label="Zoom out graph"
                className="cursor-pointer rounded-md px-2 py-1 font-mono text-[11px] font-semibold text-foreground transition-colors hover:bg-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
              >
                −
              </button>
              <span
                aria-label="Current zoom level"
                className="min-w-[40px] px-1 text-center font-mono text-[10px] tabular-nums text-muted-foreground"
              >
                {zoomPercent}%
              </span>
              <button
                type="button"
                onClick={handleZoomIn}
                title="Zoom in"
                aria-label="Zoom in graph"
                className="cursor-pointer rounded-md px-2 py-1 font-mono text-[11px] font-semibold text-foreground transition-colors hover:bg-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
              >
                +
              </button>
              <button
                type="button"
                onClick={handleFitView}
                title="Fit graph to view"
                aria-label="Fit graph to view"
                className="cursor-pointer rounded-md px-2 py-1 text-[11px] font-medium text-foreground transition-colors hover:bg-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
              >
                Fit
              </button>
            </div>

            <button
              type="button"
              onClick={handleResetGraph}
              title="Fit and reset graph layout"
              aria-label="Reset graph view"
              className="cursor-pointer rounded-lg border border-border bg-surface-muted px-2.5 py-1 text-[11px] font-medium text-foreground transition-colors hover:border-accent/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              Reset
            </button>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div
            role="group"
            aria-label="Filter graph entities"
            className="inline-flex rounded-lg border border-border bg-surface-muted p-0.5"
          >
            {(
              [
                { id: "all", label: "All" },
                { id: "person", label: "People" },
                { id: "technology", label: "Tech" },
              ] as const
            ).map((item) => {
              const active = entityFilter === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  aria-pressed={active}
                  onClick={() => updateFilters(item.id, relationFilter)}
                  className={`cursor-pointer rounded-md px-2 py-1 text-[11px] font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
                    active
                      ? "bg-surface text-foreground shadow-2xs"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </div>

          <div
            role="group"
            aria-label="Filter graph relationships"
            className="flex flex-wrap items-center gap-1.5"
          >
            <span className="hidden text-[10px] font-medium uppercase tracking-wider text-muted-foreground sm:inline">
              Relationships:
            </span>
            {(
              [
                { id: "all", label: "All Edges" },
                { id: "ADVOCATED_FOR", label: "ADVOCATED_FOR" },
                { id: "ARGUED_AGAINST", label: "ARGUED_AGAINST" },
              ] as const
            ).map((item) => {
              const active = relationFilter === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  aria-pressed={active}
                  onClick={() => updateFilters(entityFilter, item.id)}
                  className={`cursor-pointer rounded-full border px-2 py-0.5 font-mono text-[10px] font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
                    active
                      ? "border-accent bg-accent-soft text-accent"
                      : "border-border bg-surface-muted/60 text-muted-foreground hover:text-foreground"
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      <div
        data-testid="graph-canvas-container"
        className={`relative w-full bg-background/50 ${
          expanded ? "h-[360px] sm:h-[440px]" : "h-[270px] sm:h-[320px]"
        }`}
      >
        <ReactFlow<ChronoGraphNode, ChronoGraphEdge>
          className="chronograph-flow"
          nodes={nodes}
          edges={edges}
          nodeTypes={NODE_TYPES}
          edgeTypes={EDGE_TYPES}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onNodeClick={(_event, node) => {
            setSelectedEdgeId(null);
            setSelectedNodeId(node.id);
            if (node.data.citationId && onSelectCitationId) {
              onSelectCitationId(node.data.citationId);
            }
          }}
          onEdgeClick={(_event, edge) => {
            setSelectedNodeId(null);
            setSelectedEdgeId(edge.id);
            if (edge.data?.citationId && onSelectCitationId) {
              onSelectCitationId(edge.data.citationId);
            }
          }}
          onPaneClick={() => {
            setSelectedNodeId(null);
            setSelectedEdgeId(null);
          }}
          nodesDraggable
          panOnDrag
          zoomOnScroll
          zoomOnPinch
          fitView
          fitViewOptions={{ padding: 0.18 }}
          minZoom={0.45}
          maxZoom={1.75}
          nodesConnectable={false}
          proOptions={{ hideAttribution: true }}
        >
          <Background
            variant={BackgroundVariant.Dots}
            gap={18}
            size={1.2}
          />
          <Controls showInteractive={false} position="bottom-left" />
          {expanded && (
            <MiniMap
              position="bottom-right"
              pannable
              zoomable
              nodeColor={(node) =>
                node.type === "person" ? "#7c3aed" : "#0284c7"
              }
            />
          )}
        </ReactFlow>
      </div>

      {selectedNode && (
        <div
          aria-label="Selected entity details"
          className="space-y-2 border-t border-border bg-surface px-3.5 py-2.5 text-xs"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span
                className={`rounded-full px-2 py-0.5 font-mono text-[10px] font-semibold ${
                  selectedNode.data.entityType === "Person"
                    ? "bg-person-soft text-person-accent"
                    : "bg-tech-soft text-tech-accent"
                }`}
              >
                :{selectedNode.data.entityType}
              </span>
              <span className="font-semibold text-foreground">
                {selectedNode.data.label}
              </span>
            </div>
            <span className="text-[11px] text-muted-foreground">
              {selectedNode.data.entityType === "Person"
                ? selectedNode.data.role
                : `${selectedNode.data.category} · ${selectedNode.data.status}`}
            </span>
          </div>

          <p className="text-xs leading-5 text-muted-foreground">
            {selectedNode.data.summary}
          </p>

          {selectedConnections.length > 0 && (
            <div className="flex flex-wrap gap-1.5 pt-0.5">
              {selectedConnections.map((conn) => (
                <button
                  key={conn.id}
                  type="button"
                  onClick={() => handleSelectNodeById(conn.peerId)}
                  className="cursor-pointer rounded-md border border-border bg-surface-muted px-2 py-0.5 font-mono text-[10px] text-foreground transition-colors hover:border-accent/60 hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                >
                  {conn.direction === "outgoing"
                    ? `${conn.relation} → ${conn.peerLabel}`
                    : `${conn.peerLabel} → ${conn.relation}`}
                  {conn.dateLabel ? ` (${conn.dateLabel})` : ""}
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {selectedEdge && selectedEdgeEndpoints && (
        <div
          aria-label="Selected relationship details"
          className="space-y-1.5 border-t border-border bg-surface px-3.5 py-2.5 text-xs"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-mono text-[11px] font-semibold text-foreground">
              {selectedEdgeEndpoints.sourceLabel} →{" "}
              <span className="text-accent">
                {selectedEdge.data?.relation ?? "RELATED_TO"}
              </span>{" "}
              → {selectedEdgeEndpoints.targetLabel}
            </span>
            {selectedEdge.data?.dateLabel && (
              <span className="rounded bg-surface-muted px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                {selectedEdge.data.dateLabel}
              </span>
            )}
          </div>
          {selectedEdge.data?.summary && (
            <p className="text-xs leading-5 text-muted-foreground">
              {selectedEdge.data.summary}
            </p>
          )}
          <div className="flex flex-wrap items-center gap-2 pt-0.5">
            <button
              type="button"
              onClick={() => handleSelectNodeById(selectedEdge.source)}
              className="cursor-pointer rounded-md border border-border bg-surface-muted px-2 py-0.5 text-[10px] font-medium text-foreground transition-colors hover:border-accent/50"
            >
              Inspect {selectedEdgeEndpoints.sourceLabel}
            </button>
            <button
              type="button"
              onClick={() => handleSelectNodeById(selectedEdge.target)}
              className="cursor-pointer rounded-md border border-border bg-surface-muted px-2 py-0.5 text-[10px] font-medium text-foreground transition-colors hover:border-accent/50"
            >
              Inspect {selectedEdgeEndpoints.targetLabel}
            </button>
          </div>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border bg-surface/90 px-3.5 py-2 text-[11px] text-muted-foreground">
        <div className="flex flex-wrap items-center gap-3">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-person-accent" />
            Person
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-xs bg-tech-accent" />
            Technology
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-0.5 w-3.5 bg-success" />
            ADVOCATED_FOR
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-0.5 w-3.5 border-t-2 border-dashed border-warning" />
            ARGUED_AGAINST
          </span>
        </div>
        <span>Drag nodes to move · Pan &amp; zoom canvas</span>
      </div>
    </section>
  );
}

/**
 * Interactive React Flow knowledge graph showing Person, Technology, and directional relationships.
 */
export function KnowledgeGraphCanvas(props: KnowledgeGraphCanvasProps) {
  const activeDataset = props.dataset ?? DEFAULT_GRAPH_DATASET;

  return (
    <ReactFlowProvider
      key={activeDataset.id}
      initialWidth={640}
      initialHeight={props.expanded ? 420 : 310}
      initialNodes={activeDataset.nodes}
      initialEdges={activeDataset.edges}
      fitView
    >
      <InnerKnowledgeGraphCanvas {...props} dataset={activeDataset} />
    </ReactFlowProvider>
  );
}
