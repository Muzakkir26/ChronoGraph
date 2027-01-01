import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { AssistantMessage } from "@/components/chat/AssistantMessage";
import { OriginalMessage } from "@/components/chat/OriginalMessage";
import { GraphContextPanel } from "@/components/graph/GraphContextPanel";
import { ChronoWorkspace } from "@/components/layout/ChronoWorkspace";
import { getSampleCitationById } from "@/data/sampleCitations";
import { INITIAL_CITATIONS } from "@/data/sampleConversation";
import type { ChatMessage, Citation } from "@/data/types";

describe("Citation functionality across sources and edge cases", () => {
  it("tests Slack, Jira ticket, and GitHub PR citation highlighting and original message updates", async () => {
    const user = userEvent.setup();
    render(<ChronoWorkspace />);

    const responseCitations = screen.getAllByLabelText("Response citations")[0];

    // Slack citation (default selected)
    const slackBtn = within(responseCitations).getByTestId(
      "citation-slack-infra-2023-03-14",
    );
    expect(slackBtn).toHaveAttribute("data-source", "slack");
    expect(slackBtn).toHaveAttribute("data-selected", "true");
    expect(slackBtn).toHaveTextContent("Slack");
    expect(slackBtn).toHaveTextContent("#infra");
    expect(slackBtn).toHaveTextContent("2023-03-14");
    expect(slackBtn).toHaveTextContent("Selected");

    const original = screen.getByTestId("original-message");
    expect(original).toHaveAttribute("data-source", "slack");
    expect(original).toHaveTextContent("Author: Engineer_A");
    expect(original).toHaveTextContent("slack-infra-2023-03-14");

    // Jira ticket citation
    const jiraBtn = within(responseCitations).getByTestId(
      "citation-jira-ops-212-2023-04-06",
    );
    await user.click(jiraBtn);
    expect(jiraBtn).toHaveAttribute("data-source", "jira");
    expect(jiraBtn).toHaveAttribute("data-selected", "true");
    expect(slackBtn).toHaveAttribute("data-selected", "false");
    expect(screen.getByTestId("original-message")).toHaveAttribute(
      "data-source",
      "jira",
    );
    expect(screen.getByTestId("original-message")).toHaveTextContent("OPS-212");
    expect(screen.getByTestId("original-message")).toHaveTextContent(
      "Author: Engineer_B",
    );
    expect(screen.getByTestId("original-message")).toHaveTextContent(
      "2023-04-06",
    );

    // GitHub PR citation
    const githubBtn = within(responseCitations).getByTestId(
      "citation-github-pr-88-2023-06-11",
    );
    await user.click(githubBtn);
    expect(githubBtn).toHaveAttribute("data-source", "github");
    expect(githubBtn).toHaveAttribute("data-selected", "true");
    expect(jiraBtn).toHaveAttribute("data-selected", "false");
    expect(screen.getByTestId("original-message")).toHaveAttribute(
      "data-source",
      "github",
    );
    expect(screen.getByTestId("original-message")).toHaveTextContent(
      "infra/cloud-terraform",
    );
    expect(screen.getByTestId("original-message")).toHaveTextContent(
      "Author: Engineer_C",
    );
    expect(screen.getByTestId("original-message")).toHaveTextContent(
      "2023-06-11",
    );
  });

  it("handles missing or invalid citation IDs safely in lookup and assistant messages", () => {
    expect(getSampleCitationById("")).toBeUndefined();
    expect(getSampleCitationById("   ")).toBeUndefined();
    expect(getSampleCitationById("invalid-citation-id")).toBeUndefined();

    const messageWithInvalidRef: ChatMessage = {
      id: "msg-invalid-cit",
      role: "assistant",
      content: "Summary referencing an unavailable source message.",
      createdAt: "11:00 AM",
      isMock: true,
      timeline: [
        {
          date: "01 May 2023",
          summary: "Timeline item with an unknown citation reference.",
          citationId: "does-not-exist-999",
        },
      ],
      citations: [],
    };

    render(
      <AssistantMessage
        message={messageWithInvalidRef}
        selectedCitationId="does-not-exist-999"
        onSelectCitation={vi.fn()}
      />,
    );

    expect(
      screen.getByText("Timeline item with an unknown citation reference."),
    ).toBeInTheDocument();
    expect(
      screen.queryByLabelText("Response citations"),
    ).not.toBeInTheDocument();
  });

  it("renders safe fallback text in OriginalMessage for incomplete citation fields", () => {
    const incomplete: Citation = {
      id: "   ",
      source: "slack",
      label: "Slack #general",
      timestamp: "",
      author: "   ",
      channelOrRepo: "",
      excerpt: "  ",
    };

    render(<OriginalMessage citation={incomplete} />);

    const card = screen.getByTestId("original-message");
    expect(card).toHaveTextContent("Author: Unknown sender");
    expect(card).toHaveTextContent("Original message text is unavailable.");
    expect(card).toHaveTextContent("Unspecified source");
    expect(card).toHaveTextContent("Unknown date");
    expect(card).toHaveTextContent("unknown-id");
  });

  it("keeps OriginalMessage empty state when GraphContextPanel has no matching selected citation", () => {
    render(
      <GraphContextPanel
        selectedCitation={null}
        threadCitations={INITIAL_CITATIONS}
      />,
    );

    expect(screen.getByTestId("original-message-empty")).toBeInTheDocument();
    expect(screen.queryByTestId("original-message")).not.toBeInTheDocument();
  });
});
