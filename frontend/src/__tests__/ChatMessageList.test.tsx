import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ChatMessageList } from "@/components/chat/ChatMessageList";
import { INITIAL_CONVERSATION } from "@/data/sampleConversation";
import { STARTER_PROMPTS } from "@/data/samplePrompts";

describe("ChatMessageList", () => {
  it("renders empty-chat state with starter prompts and Load Example Conversation button", async () => {
    const user = userEvent.setup();
    const onSelectPrompt = vi.fn();
    const onLoadSampleThread = vi.fn();

    render(
      <ChatMessageList
        messages={[]}
        selectedCitationId={null}
        onSelectCitation={vi.fn()}
        onSelectPrompt={onSelectPrompt}
        onLoadSampleThread={onLoadSampleThread}
      />,
    );

    expect(
      screen.getByLabelText("Empty conversation state"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Explore Engineering History Over Time"),
    ).toBeInTheDocument();

    await user.click(
      screen.getByRole("button", {
        name: new RegExp(STARTER_PROMPTS[0].question, "i"),
      }),
    );
    expect(onSelectPrompt).toHaveBeenCalledWith(STARTER_PROMPTS[0].question);

    await user.click(
      screen.getByRole("button", { name: "Load Example Conversation" }),
    );
    expect(onLoadSampleThread).toHaveBeenCalledTimes(1);
  });

  it("renders multiple conversation messages, loading indicator, and error alert actions", async () => {
    const user = userEvent.setup();
    const onRetryError = vi.fn();
    const onDismissError = vi.fn();

    const { rerender } = render(
      <ChatMessageList
        messages={INITIAL_CONVERSATION}
        isResponding
        selectedCitationId={null}
        onSelectCitation={vi.fn()}
        onSelectPrompt={vi.fn()}
      />,
    );

    expect(screen.getByText("4 messages in conversation")).toBeInTheDocument();
    expect(screen.getByRole("log")).toHaveAttribute("aria-busy", "true");
    expect(screen.getByRole("status")).toHaveTextContent(
      "Querying temporal graph & citations...",
    );

    rerender(
      <ChatMessageList
        messages={INITIAL_CONVERSATION}
        isResponding={false}
        error={{
          threadId: "conv-aws-gcp-2023",
          message: "Graph endpoint returned 503.",
          failedQuestion: "What happened next?",
        }}
        selectedCitationId={null}
        onSelectCitation={vi.fn()}
        onSelectPrompt={vi.fn()}
        onRetryError={onRetryError}
        onDismissError={onDismissError}
      />,
    );

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("Could not generate a response");
    expect(alert).toHaveTextContent("Graph endpoint returned 503.");

    await user.click(screen.getByRole("button", { name: "Retry" }));
    expect(onRetryError).toHaveBeenCalledTimes(1);

    await user.click(screen.getByRole("button", { name: "Dismiss" }));
    expect(onDismissError).toHaveBeenCalledTimes(1);
  });
});
