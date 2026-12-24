import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { KnowledgeGraphCanvas } from "@/components/graph/KnowledgeGraphCanvas";
import {
  DEFAULT_GRAPH_DATASET,
  getGraphDatasetForThread,
} from "@/data/graphData";
import {
  DEFAULT_TIMELINE_DATASET,
  getTimelineDatasetForThread,
  sortTimelineEvents,
} from "@/data/timelineData";

describe("KnowledgeGraphCanvas", () => {
  it("renders React Flow container, directional arrows, and Person/Technology relationships", async () => {
    const { container } = render(
      <KnowledgeGraphCanvas dataset={DEFAULT_GRAPH_DATASET} />,
    );

    expect(
      screen.getByRole("region", { name: "Interactive Knowledge Graph" }),
    ).toBeInTheDocument();
    expect(screen.getByTestId("graph-canvas-container")).toBeInTheDocument();
    expect(screen.getByText("3 People · 3 Tech · 6 Edges")).toBeInTheDocument();

    const engineerNode = screen.getByTestId("person-node-Engineer_A");
    const awsNode = screen.getByTestId("technology-node-AWS");
    const gcpNode = screen.getByTestId("technology-node-GCP");

    expect(engineerNode).toHaveAttribute("data-entity-type", "Person");
    expect(engineerNode.className).toContain("rounded-full");
    expect(screen.getByTestId("person-node-Engineer_B")).toBeInTheDocument();
    expect(screen.getByTestId("person-node-Engineer_C")).toBeInTheDocument();

    expect(awsNode).toHaveAttribute("data-entity-type", "Technology");
    expect(awsNode).toHaveAttribute("data-tech-status", "replaced");
    expect(awsNode.className).toContain("rounded-lg");
    expect(gcpNode).toHaveAttribute("data-entity-type", "Technology");
    expect(gcpNode).toHaveAttribute("data-tech-status", "adopted");
    expect(screen.getByTestId("technology-node-Terraform")).toBeInTheDocument();

    const advocatedEdgeLabel = await screen.findByTestId(
      "edge-label-e-enga-gcp",
    );
    const arguedAgainstEdgeLabel = screen.getByTestId("edge-label-e-enga-aws");
    expect(advocatedEdgeLabel).toHaveAttribute(
      "data-relation",
      "ADVOCATED_FOR",
    );
    expect(arguedAgainstEdgeLabel).toHaveAttribute(
      "data-relation",
      "ARGUED_AGAINST",
    );
    expect(advocatedEdgeLabel).toHaveTextContent("ADVOCATED_FOR");
    expect(arguedAgainstEdgeLabel).toHaveTextContent("ARGUED_AGAINST");

    // Verify directional SVG marker definitions & marker-end links are present
    await waitFor(() => {
      const edgePaths = container.querySelectorAll(".react-flow__edge-path");
      expect(edgePaths.length).toBe(DEFAULT_GRAPH_DATASET.edges.length);
      expect(edgePaths[0]).toHaveAttribute("marker-end");
    });
  });

  it("supports zoom, fit, reset controls, filtering, and inspecting clicked nodes and edges", async () => {
    const user = userEvent.setup();
    const onSelectCitationId = vi.fn();

    render(
      <KnowledgeGraphCanvas
        dataset={DEFAULT_GRAPH_DATASET}
        expanded
        onSelectCitationId={onSelectCitationId}
      />,
    );

    // Wait for edge measurement before interacting
    await screen.findByTestId("edge-label-e-enga-gcp");

    // Verify zoom, fit, and reset controls are rendered and interactive
    expect(screen.getByLabelText("Current zoom level")).toHaveTextContent("%");
    await user.click(screen.getByRole("button", { name: "Zoom in graph" }));
    await user.click(screen.getByRole("button", { name: "Zoom out graph" }));
    await user.click(screen.getByRole("button", { name: "Fit graph to view" }));

    // Select a Person node and verify relationship chip jumps to connected Technology node
    fireEvent.click(screen.getByTestId("person-node-Engineer_A"));
    const detailsPanel = screen.getByLabelText("Selected entity details");
    expect(detailsPanel).toHaveTextContent("Engineer_A");
    expect(detailsPanel).toHaveTextContent("ARGUED_AGAINST → AWS");
    expect(onSelectCitationId).toHaveBeenCalledWith("slack-infra-2023-03-14");

    await user.click(
      screen.getByRole("button", { name: /ARGUED_AGAINST → AWS/i }),
    );
    expect(
      screen.getByLabelText("Selected entity details"),
    ).toHaveTextContent("AWS");

    // Click an edge directly to inspect relationship details
    fireEvent.click(screen.getByTestId("rf__edge-e-enga-gcp"));
    const edgePanel = screen.getByLabelText("Selected relationship details");
    expect(edgePanel).toHaveTextContent("Engineer_A");
    expect(edgePanel).toHaveTextContent("ADVOCATED_FOR");
    expect(edgePanel).toHaveTextContent("GCP");

    // Jump from edge details back to target node
    await user.click(screen.getByRole("button", { name: "Inspect GCP" }));
    expect(
      screen.getByLabelText("Selected entity details"),
    ).toHaveTextContent("GCP");
    expect(onSelectCitationId).toHaveBeenCalledWith("github-pr-88-2023-06-11");

    // Filter by ADVOCATED_FOR relationship
    await user.click(screen.getByRole("button", { name: "ADVOCATED_FOR" }));
    expect(screen.getByTestId("edge-label-e-enga-gcp")).toBeInTheDocument();
    expect(
      screen.queryByTestId("edge-label-e-enga-aws"),
    ).not.toBeInTheDocument();

    // Filter by ARGUED_AGAINST relationship
    await user.click(screen.getByRole("button", { name: "ARGUED_AGAINST" }));
    expect(screen.getByTestId("edge-label-e-enga-aws")).toBeInTheDocument();
    expect(screen.getByTestId("edge-label-e-engb-gcp")).toBeInTheDocument();
    expect(
      screen.queryByTestId("edge-label-e-enga-gcp"),
    ).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "All Edges" }));
    await user.click(screen.getByRole("button", { name: "People" }));
    expect(screen.getByTestId("person-node-Engineer_A")).toBeInTheDocument();
    expect(screen.queryByTestId("technology-node-AWS")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Tech" }));
    expect(screen.getByTestId("technology-node-GCP")).toBeInTheDocument();
    expect(
      screen.queryByTestId("person-node-Engineer_A"),
    ).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Reset graph view" }));
    expect(screen.getByTestId("person-node-Engineer_A")).toBeInTheDocument();
    expect(screen.getByTestId("technology-node-AWS")).toBeInTheDocument();
    expect(
      await screen.findByTestId("edge-label-e-enga-gcp"),
    ).toBeInTheDocument();
  });

  it("keeps graph and timeline mock datasets consistent across all threads", () => {
    const graphCitations = new Set(
      DEFAULT_GRAPH_DATASET.nodes
        .map((node) => node.data.citationId)
        .filter((id): id is string => Boolean(id)),
    );
    const graphLabels = new Set(
      DEFAULT_GRAPH_DATASET.nodes.map((node) => node.data.label),
    );

    const sortedEvents = sortTimelineEvents(
      DEFAULT_TIMELINE_DATASET.events,
      "asc",
    );
    expect(sortedEvents.map((event) => event.date)).toEqual([
      "2023-03-14",
      "2023-04-06",
      "2023-06-11",
    ]);

    for (const event of sortedEvents) {
      expect(event.citationId).toBeDefined();
      expect(graphCitations.has(event.citationId!)).toBe(true);
      expect(graphLabels.has(event.person)).toBe(true);
      for (const tech of event.technologies) {
        expect(graphLabels.has(tech)).toBe(true);
      }
    }

    // Confirm Redis thread resolves matching Redis graph and timeline datasets
    const redisGraph = getGraphDatasetForThread("conv-redis-sessions-2025", []);
    const redisTimeline = getTimelineDatasetForThread(
      "conv-redis-sessions-2025",
      [],
    );
    expect(redisGraph.id).toBe("graph-redis-sessions");
    expect(redisTimeline.id).toBe("timeline-redis-sessions");
  });
});
