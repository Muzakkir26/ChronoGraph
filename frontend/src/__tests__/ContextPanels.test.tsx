import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { GraphContextPanel } from "@/components/graph/GraphContextPanel";
import { SourcesView } from "@/components/layout/SourcesView";
import { INITIAL_CITATIONS } from "@/data/sampleConversation";

describe("GraphContextPanel and SourcesView", () => {
  it("renders empty citation hint and expanded graph schema views", async () => {
    const user = userEvent.setup();
    const onSelectCitation = vi.fn();
    const onBackToChat = vi.fn();

    const { rerender } = render(
      <GraphContextPanel selectedCitation={null} />,
    );

    expect(
      screen.getByText(/Click any citation pill in the conversation/i),
    ).toBeInTheDocument();
    expect(screen.getByTestId("person-node-Engineer_A")).toBeInTheDocument();
    expect(screen.getByTestId("technology-node-AWS")).toBeInTheDocument();
    expect(screen.getByText(":Decision")).toBeInTheDocument();

    rerender(
      <GraphContextPanel
        selectedCitation={INITIAL_CITATIONS[0]}
        threadCitations={INITIAL_CITATIONS}
        onSelectCitation={onSelectCitation}
        expanded
        onBackToChat={onBackToChat}
      />,
    );

    expect(screen.getByText("Author: Engineer_A")).toBeInTheDocument();
    expect(screen.getByText("Temporal Relationships")).toBeInTheDocument();
    expect(screen.getByText("SUPERSEDES")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Jira OPS-212" }));
    expect(onSelectCitation).toHaveBeenCalledWith(INITIAL_CITATIONS[1]);

    await user.click(screen.getByRole("button", { name: "Back to Chat" }));
    expect(onBackToChat).toHaveBeenCalledTimes(1);
  });

  it("switches between Graph and Timeline tabs inside GraphContextPanel", async () => {
    const user = userEvent.setup();

    render(
      <GraphContextPanel
        selectedCitation={INITIAL_CITATIONS[0]}
        threadCitations={INITIAL_CITATIONS}
      />,
    );

    const timelineTab = screen.getByRole("tab", { name: "Timeline" });
    await user.click(timelineTab);

    expect(timelineTab).toHaveAttribute("aria-selected", "true");
    expect(
      screen.getByRole("region", { name: "Engineering Decision Timeline" }),
    ).toBeInTheDocument();
    expect(screen.getByText("14 Mar 2023")).toBeInTheDocument();
    expect(screen.getByText("06 Apr 2023")).toBeInTheDocument();
    expect(screen.getByText("11 Jun 2023")).toBeInTheDocument();
  });

  it("renders indexed sources and runs source prompts", async () => {
    const user = userEvent.setup();
    const onAskSourceQuestion = vi.fn();
    const onBackToChat = vi.fn();

    render(
      <SourcesView
        onAskSourceQuestion={onAskSourceQuestion}
        onBackToChat={onBackToChat}
      />,
    );

    expect(
      screen.getByText("Connected Engineering Sources"),
    ).toBeInTheDocument();
    expect(screen.getByText("#infra & #architecture")).toBeInTheDocument();

    await user.click(
      screen.getByRole("button", {
        name: /What concerns were raised in Slack before the cloud migration\?/i,
      }),
    );
    expect(onAskSourceQuestion).toHaveBeenCalledWith(
      "What concerns were raised in Slack before the cloud migration?",
    );

    await user.click(screen.getByRole("button", { name: "Back to Chat" }));
    expect(onBackToChat).toHaveBeenCalledTimes(1);
  });
});
