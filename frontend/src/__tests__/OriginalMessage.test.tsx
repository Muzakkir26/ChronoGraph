import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { OriginalMessage } from "@/components/chat/OriginalMessage";
import { SAMPLE_CITATIONS } from "@/data/sampleCitations";

describe("OriginalMessage", () => {
  it("renders empty prompt when no citation is selected", () => {
    render(<OriginalMessage citation={null} />);

    expect(screen.getByTestId("original-message-empty")).toBeInTheDocument();
    expect(
      screen.getByText(/Click any citation pill in the conversation/i),
    ).toBeInTheDocument();
  });

  it("displays original Slack message with sender name, date, source platform, and message ID", async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    const onPrev = vi.fn();
    const onNext = vi.fn();
    const slackCitation = SAMPLE_CITATIONS[0];

    render(
      <OriginalMessage
        citation={slackCitation}
        onClose={onClose}
        currentIndex={0}
        totalCount={3}
        onPrev={onPrev}
        onNext={onNext}
      />,
    );

    const card = screen.getByTestId("original-message");
    expect(card).toHaveAttribute("data-source", "slack");
    expect(card).toHaveAttribute("data-citation-id", slackCitation.id);
    expect(card).toHaveTextContent("Slack");
    expect(card).toHaveTextContent("#infra");
    expect(card).toHaveTextContent("Author: Engineer_A");
    expect(card).toHaveTextContent("2023-03-14");
    expect(card).toHaveTextContent(slackCitation.timestamp);
    expect(card).toHaveTextContent(slackCitation.excerpt);
    expect(card).toHaveTextContent(slackCitation.id);
    expect(card).toHaveTextContent("Citation 1 of 3");

    await user.click(screen.getByRole("button", { name: "Next citation" }));
    expect(onNext).toHaveBeenCalledTimes(1);

    await user.click(screen.getByRole("button", { name: "Previous citation" }));
    expect(onPrev).toHaveBeenCalledTimes(1);

    await user.click(
      screen.getByRole("button", { name: "Close original message panel" }),
    );
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("displays Jira and GitHub source platform labels accurately", () => {
    const jiraCitation = SAMPLE_CITATIONS[1];
    const { rerender } = render(<OriginalMessage citation={jiraCitation} />);

    expect(screen.getByTestId("original-message")).toHaveAttribute(
      "data-source",
      "jira",
    );
    expect(
      screen.getByLabelText("Original Jira message"),
    ).toHaveTextContent("Author: Engineer_B");

    const githubCitation = SAMPLE_CITATIONS[4];
    rerender(<OriginalMessage citation={githubCitation} />);

    expect(screen.getByTestId("original-message")).toHaveAttribute(
      "data-source",
      "github",
    );
    expect(
      screen.getByLabelText("Original GitHub message"),
    ).toHaveTextContent("Author: Engineer_C");
  });
});
