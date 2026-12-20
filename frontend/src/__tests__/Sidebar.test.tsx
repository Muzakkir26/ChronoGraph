import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Sidebar } from "@/components/layout/Sidebar";
import { INITIAL_CONVERSATION_THREADS } from "@/data/sampleConversation";

describe("Sidebar", () => {
  it("renders branding, navigation items, and conversation history", async () => {
    const user = userEvent.setup();
    const onSelectSection = vi.fn();
    const onSelectThread = vi.fn();
    const onNewChat = vi.fn();
    const onDeleteThread = vi.fn();
    const onCloseMobile = vi.fn();

    render(
      <Sidebar
        activeSection="chat"
        onSelectSection={onSelectSection}
        threads={INITIAL_CONVERSATION_THREADS}
        activeThreadId={INITIAL_CONVERSATION_THREADS[0].id}
        onSelectThread={onSelectThread}
        onNewChat={onNewChat}
        onDeleteThread={onDeleteThread}
        isCollapsed={false}
        onToggleCollapse={vi.fn()}
        isMobileOpen={false}
        onCloseMobile={onCloseMobile}
      />,
    );

    expect(screen.getByText("ChronoGraph")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Timeline Chat" }),
    ).toHaveAttribute("aria-current", "page");

    await user.click(screen.getByRole("button", { name: "Start a new chat" }));
    expect(onNewChat).toHaveBeenCalledTimes(1);

    await user.click(screen.getByRole("button", { name: "Knowledge Graph" }));
    expect(onSelectSection).toHaveBeenCalledWith("graph");

    await user.click(
      screen.getByRole("button", { name: /^Redis Session Cache Decision/i }),
    );
    expect(onSelectThread).toHaveBeenCalledWith("conv-redis-sessions-2025");

    await user.click(
      screen.getByRole("button", {
        name: "Remove Redis Session Cache Decision",
      }),
    );
    expect(onDeleteThread).toHaveBeenCalledWith("conv-redis-sessions-2025");
    expect(onSelectThread).toHaveBeenCalledTimes(1);
  });

  it("shows empty history state and supports collapse and mobile Escape close", async () => {
    const user = userEvent.setup();
    const onToggleCollapse = vi.fn();
    const onCloseMobile = vi.fn();

    const { rerender } = render(
      <Sidebar
        activeSection="sources"
        onSelectSection={vi.fn()}
        threads={[]}
        activeThreadId={null}
        onSelectThread={vi.fn()}
        onNewChat={vi.fn()}
        onDeleteThread={vi.fn()}
        isCollapsed={false}
        onToggleCollapse={onToggleCollapse}
        isMobileOpen
        onCloseMobile={onCloseMobile}
      />,
    );

    expect(screen.getByText(/No saved conversations yet/i)).toBeInTheDocument();

    fireEvent.keyDown(window, { key: "Escape" });
    expect(onCloseMobile).toHaveBeenCalledTimes(1);

    await user.click(screen.getByRole("button", { name: "Collapse sidebar" }));
    expect(onToggleCollapse).toHaveBeenCalledTimes(1);

    rerender(
      <Sidebar
        activeSection="sources"
        onSelectSection={vi.fn()}
        threads={[]}
        activeThreadId={null}
        onSelectThread={vi.fn()}
        onNewChat={vi.fn()}
        onDeleteThread={vi.fn()}
        isCollapsed
        onToggleCollapse={onToggleCollapse}
        isMobileOpen={false}
        onCloseMobile={onCloseMobile}
      />,
    );

    expect(
      screen.getAllByRole("button", { name: "Expand sidebar" }).length,
    ).toBeGreaterThan(0);
  });
});
