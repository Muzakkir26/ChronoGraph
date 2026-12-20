import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { ChatInput, MAX_QUERY_LENGTH } from "@/components/chat/ChatInput";

function ControlledChatInput({
  onSubmit,
  isSubmitting = false,
}: {
  onSubmit: () => void;
  isSubmitting?: boolean;
}) {
  const [value, setValue] = useState("");
  return (
    <ChatInput
      value={value}
      onChange={setValue}
      onSubmit={onSubmit}
      isSubmitting={isSubmitting}
    />
  );
}

describe("ChatInput", () => {
  it("submits with Send button and Enter key, while Shift+Enter keeps multiline text", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();

    render(<ControlledChatInput onSubmit={onSubmit} />);

    const textbox = screen.getByRole("textbox", { name: "Message input box" });
    const sendButton = screen.getByRole("button", { name: "Send message" });
    expect(sendButton).toBeDisabled();

    await user.type(textbox, "Why did we choose Redis?{Shift>}{Enter}{/Shift}Give citations");
    expect(textbox).toHaveValue("Why did we choose Redis?\nGive citations");
    expect(onSubmit).not.toHaveBeenCalled();
    expect(sendButton).toBeEnabled();

    await user.click(sendButton);
    expect(onSubmit).toHaveBeenCalledTimes(1);

    await user.type(textbox, "{Enter}");
    expect(onSubmit).toHaveBeenCalledTimes(2);

    await user.click(
      screen.getByRole("button", { name: "Clear message input" }),
    );
    expect(textbox).toHaveValue("");
    expect(sendButton).toBeDisabled();
  });

  it("shows validation error on blank Enter submission and over-limit input", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();

    render(<ControlledChatInput onSubmit={onSubmit} />);

    const textbox = screen.getByRole("textbox", { name: "Message input box" });
    await user.click(textbox);
    await user.keyboard("{Enter}");

    expect(screen.getByRole("alert")).toHaveTextContent(
      "Please enter a question before sending.",
    );
    expect(onSubmit).not.toHaveBeenCalled();

    const longText = "a".repeat(MAX_QUERY_LENGTH + 5);
    await user.click(textbox);
    await user.paste(longText);

    expect(screen.getByRole("alert")).toHaveTextContent(
      `Questions must be ${MAX_QUERY_LENGTH} characters or fewer.`,
    );
    expect(
      screen.getByText(`${MAX_QUERY_LENGTH + 5}/${MAX_QUERY_LENGTH}`),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Send message" })).toBeDisabled();
  });

  it("displays loading state on Send button while submitting", () => {
    render(
      <ChatInput
        value="Follow-up query"
        onChange={vi.fn()}
        onSubmit={vi.fn()}
        isSubmitting
      />,
    );

    const sendButton = screen.getByRole("button", { name: "Send message" });
    expect(sendButton).toBeDisabled();
    expect(sendButton).toHaveTextContent("Sending...");
  });
});
