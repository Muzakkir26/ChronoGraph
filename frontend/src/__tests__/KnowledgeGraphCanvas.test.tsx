import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { KnowledgeGraphCanvas } from "@/components/graph/KnowledgeGraphCanvas";
import { DEFAULT_GRAPH_DATASET } from "@/data/graphData";

describe("KnowledgeGraphCanvas", () => {
  it("renders React Flow container, directional arrows, and Person/Technology relationships", () => {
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

    const advocatedEdgeLabel = screen.getByTestId("edge-label-e-enga-gcp");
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
    const edgePaths = container.querySelectorAll(".react-flow__edge-path");
    expect(edgePaths.length).toBe(DEFAULT_GRAPH_DATASET.edges.length);
    expect(edgePaths[0]).toHaveAttribute("marker-end");
  });

  it("filters entities and relationships, and inspects clicked nodes and edges", async () => {
    const user = userEvent.setup();
    const onSelectCitationId = vi.fn();

    render(
      <KnowledgeGraphCanvas
        dataset={DEFAULT_GRAPH_DATASET}
        expanded
        onSelectCitationId={onSelectCitationId}
      />,
    );

    fireEvent.click(screen.getByTestId("person-node-Engineer_A"));
    expect(
      screen.getByLabelText("Selected entity details"),
    ).toHaveTextContent("Engineer_A");
    expect(
      screen.getByLabelText("Selected entity details"),
    ).toHaveTextContent("ARGUED_AGAINST → AWS");
    expect(onSelectCitationId).toHaveBeenCalledWith("slack-infra-2023-03-14");

    fireEvent.click(screen.getByTestId("technology-node-GCP"));
    expect(
      screen.getByLabelText("Selected entity details"),
    ).toHaveTextContent("GCP");
    expect(onSelectCitationId).toHaveBeenCalledWith("github-pr-88-2023-06-11");

    // Filter by ADVOCATED_FOR relationship
    await user.click(
      screen.getByRole("button", { name: "ADVOCATED_FOR" }),
    );
    expect(screen.getByTestId("edge-label-e-enga-gcp")).toBeInTheDocument();
    expect(
      screen.queryByTestId("edge-label-e-enga-aws"),
    ).not.toBeInTheDocument();

    // Filter by ARGUED_AGAINST relationship
    await user.click(
      screen.getByRole("button", { name: "ARGUED_AGAINST" }),
    );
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
    expect(screen.getByTestId("edge-label-e-enga-gcp")).toBeInTheDocument();
  });
});
