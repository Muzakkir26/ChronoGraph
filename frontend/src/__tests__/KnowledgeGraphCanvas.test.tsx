import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { KnowledgeGraphCanvas } from "@/components/graph/KnowledgeGraphCanvas";
import { DEFAULT_GRAPH_DATASET } from "@/data/graphData";

describe("KnowledgeGraphCanvas", () => {
  it("renders React Flow container with Person and Technology nodes including Engineer_A, AWS, and GCP", () => {
    render(<KnowledgeGraphCanvas dataset={DEFAULT_GRAPH_DATASET} />);

    expect(
      screen.getByRole("region", { name: "Interactive Knowledge Graph" }),
    ).toBeInTheDocument();
    expect(screen.getByTestId("graph-canvas-container")).toBeInTheDocument();
    expect(screen.getByText("3 People · 3 Tech")).toBeInTheDocument();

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
  });

  it("filters between Person and Technology entities and inspects clicked nodes", async () => {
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
  });
});
