import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { AppHeader } from "@/components/layout/AppHeader";

describe("AppHeader", () => {
  it("renders ChronoGraph title, subtitle, and section breadcrumb", () => {
    render(
      <AppHeader
        activeSection="chat"
        activeThreadTitle="AWS to GCP Migration Concerns"
        onOpenMobileSidebar={vi.fn()}
        onNewChat={vi.fn()}
      />,
    );

    expect(
      screen.getByRole("heading", { name: "ChronoGraph" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Engineering History Explorer")).toBeInTheDocument();
    expect(screen.getByText("Timeline Chat")).toBeInTheDocument();
    expect(screen.getByText("AWS to GCP Migration Concerns")).toBeInTheDocument();
    expect(screen.getByText("Temporal GraphRAG")).toBeInTheDocument();
  });

  it("wires mobile sidebar toggle and New Chat quick button", async () => {
    const user = userEvent.setup();
    const onOpenMobileSidebar = vi.fn();
    const onNewChat = vi.fn();

    render(
      <AppHeader
        activeSection="graph"
        activeThreadTitle="New Timeline Chat"
        isMobileSidebarOpen={false}
        onOpenMobileSidebar={onOpenMobileSidebar}
        onNewChat={onNewChat}
      />,
    );

    const toggleButton = screen.getByRole("button", {
      name: "Open navigation sidebar",
    });
    expect(toggleButton).toHaveAttribute("aria-expanded", "false");

    await user.click(toggleButton);
    expect(onOpenMobileSidebar).toHaveBeenCalledTimes(1);

    await user.click(screen.getByRole("button", { name: "New Chat" }));
    expect(onNewChat).toHaveBeenCalledTimes(1);
    expect(screen.getByText("Knowledge Graph")).toBeInTheDocument();
  });
});
