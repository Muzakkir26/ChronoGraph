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
  type NodeTypes,
} from "@xyflow/react";
import { DEFAULT_GRAPH_DATASET } from "@/data/graphData";
import type {
  ChronoGraphEdge,
  ChronoGraphNode,
  GraphDataset,
} from "@/data/types";
import { PersonNode } from "./PersonNode";
import { TechnologyNode } from "./TechnologyNode";

type EntityFilter = "all" | "person" | "technology";

interface KnowledgeGraphCanvasProps {
  dataset?: GraphDataset;
  expanded?: boolean;
  onSelectCitationId?: (citationId: string) => void;
}

const NODE_TYPES = {
  person: PersonNode,
  technology: TechnologyNode,
} as unknown as NodeTypes;

function filterDataset(
  dataset: GraphDataset,
  filter: EntityFilter,
): { nodes: ChronoGraphNode[]; edges: ChronoGraphEdge[] } {
  if (filter === "all") {
    return { nodes: dataset.nodes, edges: dataset.edges };
  }

  const visibleNodes = dataset.nodes.filter((node) => node.type === filter);
  const visibleIds = new Set(visibleNodes.map((node) => node.id));
  const visibleEdges = dataset.edges.filter(
    (edge) => visibleIds.has(edge.source) && visibleIds.has(edge.target),
  );

  return { nodes: visibleNodes, edges: visibleEdges };
}

function InnerKnowledgeGraphCanvas({
  dataset = DEFAULT_GRAPH_DATASET,
  expanded = false,
  onSelectCitationId,
}: KnowledgeGraphCanvasProps) {
  const [filter, setFilter] = useState<EntityFilter>("all");
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const { fitView } = useReactFlow<ChronoGraphNode, ChronoGraphEdge>();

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

  const selectedNode = useMemo(
    () => nodes.find((node) => node.id === selectedNodeId) ?? null,
    [nodes, selectedNodeId],
  );

  const selectedConnections = useMemo(() => {
    if (!selectedNode) return [];
    return dataset.edges
      .filter(
        (edge) =>
          edge.source === selectedNode.id || edge.target === selectedNode.id,
      )
      .map((edge) => {
        const peerId =
          edge.source === selectedNode.id ? edge.target : edge.source;
        const peerNode = dataset.nodes.find((n) => n.id === peerId);
        return {
          id: edge.id,
          relation: edge.data?.relation ?? "RELATED_TO",
          dateLabel: edge.data?.dateLabel,
          peerLabel: peerNode?.data.label ?? peerId,
        };
      });
  }, [selectedNode, dataset.edges, dataset.nodes]);

  function handleFilterChange(nextFilter: EntityFilter) {
    const next = filterDataset(dataset, nextFilter);
    setFilter(nextFilter);
    setNodes(next.nodes);
    setEdges(next.edges);
    if (
      selectedNodeId &&
      !next.nodes.some((node) => node.id === selectedNodeId)
    ) {
      setSelectedNodeId(null);
    }
    void fitView({ padding: 0.18, duration: 200 });
  }

  function handleResetGraph() {
    setFilter("all");
    setSelectedNodeId(null);
    setNodes(dataset.nodes);
    setEdges(dataset.edges);
    void fitView({ padding: 0.18, duration: 250 });
  }

  return (
    <section
      aria-label="Interactive Knowledge Graph"
      className="flex flex-col overflow-hidden rounded-xl border border-border bg-surface-muted/30"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border bg-surface px-3.5 py-2.5">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="truncate text-xs font-semibold text-foreground">
              {dataset.title}
            </h3>
            <span className="rounded-full border border-border bg-surface-muted px-2 py-0.5 font-mono text-[10px] tabular-nums text-muted-foreground">
              {peopleCount} People · {techCount} Tech
            </span>
          </div>
          <p className="truncate text-[11px] text-muted-foreground">
            {dataset.subtitle}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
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
              const active = filter === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  aria-pressed={active}
                  onClick={() => handleFilterChange(item.id)}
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

      <div
        data-testid="graph-canvas-container"
        className={`relative w-full bg-background/50 ${
          expanded ? "h-[380px] sm:h-[440px]" : "h-[280px] sm:h-[310px]"
        }`}
      >
        <ReactFlow<ChronoGraphNode, ChronoGraphEdge>
          className="chronograph-flow"
          nodes={nodes}
          edges={edges}
          nodeTypes={NODE_TYPES}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onNodeClick={(_event, node) => {
            setSelectedNodeId(node.id);
            if (node.data.citationId && onSelectCitationId) {
              onSelectCitationId(node.data.citationId);
            }
          }}
          onPaneClick={() => setSelectedNodeId(null)}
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
                <span
                  key={conn.id}
                  className="rounded-md border border-border bg-surface-muted px-2 py-0.5 font-mono text-[10px] text-foreground"
                >
                  {conn.relation} → {conn.peerLabel}
                  {conn.dateLabel ? ` (${conn.dateLabel})` : ""}
                </span>
              ))}
            </div>
          )}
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
        </div>
        <span>Drag nodes or click an entity to inspect</span>
      </div>
    </section>
  );
}

/**
 * Interactive React Flow knowledge graph showing Person and Technology entities.
 */
export function KnowledgeGraphCanvas(props: KnowledgeGraphCanvasProps) {
  const activeDataset = props.dataset ?? DEFAULT_GRAPH_DATASET;

  return (
    <ReactFlowProvider
      key={activeDataset.id}
      initialWidth={640}
      initialHeight={props.expanded ? 420 : 300}
      initialNodes={activeDataset.nodes}
      initialEdges={activeDataset.edges}
      fitView
    >
      <InnerKnowledgeGraphCanvas {...props} dataset={activeDataset} />
    </ReactFlowProvider>
  );
}
