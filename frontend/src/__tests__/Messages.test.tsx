import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import {
  AssistantMessage,
  AssistantTypingBubble,
} from "@/components/chat/AssistantMessage";
import { UserMessage } from "@/components/chat/UserMessage";
import { INITIAL_CONVERSATION } from "@/data/sampleConversation";

describe("UserMessage and AssistantMessage", () => {
  it("renders user message content, timestamp, and copy feedback", async () => {
    const user = userEvent.setup();
    const writeText = vi
      .spyOn(navigator.clipboard, "writeText")
      .mockResolvedValue(undefined);

    render(<UserMessage message={INITIAL_CONVERSATION[0]} />);

    expect(screen.getByText(INITIAL_CONVERSATION[0].content)).toBeInTheDocument();
    expect(screen.getAllByText("You").length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText("10:14 AM")).toBeInTheDocument();

    const copyBtn = screen.getByRole("button", { name: "Copy user message" });
    await user.click(copyBtn);
    expect(writeText).toHaveBeenCalledWith(INITIAL_CONVERSATION[0].content);
    expect(copyBtn).toHaveTextContent("Copied");
  });

  it("renders assistant timeline, citations, takeaways, follow-ups, and copy action", async () => {
    const user = userEvent.setup();
    const onSelectCitation = vi.fn();
    const onFollowUp = vi.fn();
    const writeText = vi
      .spyOn(navigator.clipboard, "writeText")
      .mockResolvedValue(undefined);

    const assistantMsg = INITIAL_CONVERSATION[3];
    render(
      <AssistantMessage
        message={assistantMsg}
        selectedCitationId={assistantMsg.citations?.[0]?.id ?? null}
        onSelectCitation={onSelectCitation}
        isLatest
        isResponding={false}
        onFollowUp={onFollowUp}
      />,
    );

    expect(screen.getByText("ChronoGraph")).toBeInTheDocument();
    expect(screen.getByText("Mock Response")).toBeInTheDocument();
    expect(screen.getByText("10:16 AM")).toBeInTheDocument();
    expect(screen.getByText("10 Apr 2023")).toBeInTheDocument();
    expect(screen.getByText(assistantMsg.content)).toBeInTheDocument();
    expect(
      screen.getByText("Weighted blue-green DNS cutover"),
    ).toBeInTheDocument();

    const citationSection = screen.getByLabelText("Response citations");
    expect(citationSection).toHaveTextContent("GitHub");
    expect(citationSection).toHaveTextContent("infotact/cloud-terraform");
    expect(citationSection).toHaveTextContent("2023-05-28");

    const citationButtons = screen.getAllByRole("button", {
      name: /GitHub PR #81/i,
    });
    await user.click(citationButtons[citationButtons.length - 1]);
    expect(onSelectCitation).toHaveBeenCalledWith(
      expect.objectContaining({ id: "github-pr-81-2023-05-28" }),
    );

    await user.click(
      screen.getByRole("button", {
        name: "How did we migrate session caching to Redis?",
      }),
    );
    expect(onFollowUp).toHaveBeenCalledWith(
      "How did we migrate session caching to Redis?",
    );

    await user.click(
      screen.getByRole("button", { name: "Copy assistant response" }),
    );
    expect(writeText).toHaveBeenCalledTimes(1);
    expect(
      screen.getByRole("button", { name: "Copy assistant response" }),
    ).toHaveTextContent("Copied");
  });

  it("renders accessible loading indicator in AssistantTypingBubble", () => {
    render(<AssistantTypingBubble />);

    const status = screen.getByRole("status");
    expect(status).toHaveTextContent("Querying temporal graph & citations...");
    expect(screen.getByText("Generating...")).toBeInTheDocument();
  });
});
