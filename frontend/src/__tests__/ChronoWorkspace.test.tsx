import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import Home from "@/app/page";
import { ChronoWorkspace } from "@/components/layout/ChronoWorkspace";
import { buildMockAssistantResponse } from "@/data/mockResponder";
import { INITIAL_CONVERSATION_THREADS } from "@/data/sampleConversation";

describe("ChronoWorkspace and Home page", () => {
  it("renders Home page with initial multi-turn thread and citations", () => {
    render(<Home />);

    expect(
      screen.getByRole("heading", { name: "ChronoGraph" }),
    ).toBeInTheDocument();
    expect(screen.getByText("4 messages in conversation")).toBeInTheDocument();
    expect(screen.getByText("Author: Engineer_A")).toBeInTheDocument();
    expect(screen.getByTestId("person-node-Engineer_A")).toBeInTheDocument();
    expect(screen.getByTestId("technology-node-AWS")).toBeInTheDocument();
    expect(screen.getByTestId("technology-node-GCP")).toBeInTheDocument();
  });

  it("supports starting a new chat, loading indicator, submitting a question, and updating citations", async () => {
    const user = userEvent.setup();
    let resolveReply!: (value: ReturnType<typeof buildMockAssistantResponse>) => void;
    const onGenerateResponse = vi.fn(
      () =>
        new Promise<ReturnType<typeof buildMockAssistantResponse>>((resolve) => {
          resolveReply = resolve;
        }),
    );

    render(
      <ChronoWorkspace
        responseDelayMs={10}
        onGenerateResponse={onGenerateResponse}
      />,
    );

    const newChatButtons = screen.getAllByRole("button", {
      name: /New Chat|Start a new chat/i,
    });
    await user.click(newChatButtons[0]);

    expect(
      screen.getByLabelText("Empty conversation state"),
    ).toBeInTheDocument();

    const textbox = screen.getByRole("textbox", { name: "Message input box" });
    await user.type(textbox, "Why did we replace Memcached with Redis?{Enter}");

    const chatLog = screen.getByRole("log", { name: "Conversation messages" });
    expect(
      within(chatLog).getByText("Why did we replace Memcached with Redis?"),
    ).toBeInTheDocument();
    await waitFor(() => {
      expect(within(chatLog).getByRole("status")).toHaveTextContent(
        "Querying temporal graph & citations...",
      );
    });

    resolveReply(
      buildMockAssistantResponse(
        "Why did we replace Memcached with Redis?",
        "10:25 AM",
      ),
    );

    await waitFor(() => {
      expect(
        within(chatLog).getByText(
          /Session caching moved from Memcached to Redis Cluster/i,
        ),
      ).toBeInTheDocument();
    });

    expect(screen.getByText("2 messages in conversation")).toBeInTheDocument();
    expect(screen.getByText("Author: sneha")).toBeInTheDocument();
    expect(screen.getByTestId("technology-node-Redis")).toBeInTheDocument();
    expect(screen.getByTestId("technology-node-Memcached")).toBeInTheDocument();
  });

  it("displays an error alert on failed response and recovers cleanly on Retry", async () => {
    const user = userEvent.setup();
    const onGenerateResponse = vi
      .fn()
      .mockRejectedValueOnce(new Error("Temporary Neo4j timeout"))
      .mockImplementationOnce(async (question, prev) =>
        buildMockAssistantResponse(question, "10:20 AM", prev),
      );

    render(
      <ChronoWorkspace
        initialThreads={[INITIAL_CONVERSATION_THREADS[0]]}
        responseDelayMs={10}
        onGenerateResponse={onGenerateResponse}
      />,
    );

    const textbox = screen.getByRole("textbox", { name: "Message input box" });
    await user.type(textbox, "How did FastAPI get adopted?{Enter}");

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Temporary Neo4j timeout");

    const chatLog = screen.getByRole("log", { name: "Conversation messages" });
    expect(
      within(chatLog).getAllByText("How did FastAPI get adopted?"),
    ).toHaveLength(1);

    await user.click(screen.getByRole("button", { name: "Retry" }));

    await waitFor(() => {
      expect(
        within(chatLog).getByText(/FastAPI with Pydantic v2 validation/i),
      ).toBeInTheDocument();
    });

    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(
      within(chatLog).getAllByText("How did FastAPI get adopted?"),
    ).toHaveLength(1);
  });

  it("navigates between Chat, Knowledge Graph, Decision Timeline, Data Sources, and mobile view tabs", async () => {
    const user = userEvent.setup();
    render(<ChronoWorkspace responseDelayMs={10} />);

    await user.click(screen.getByRole("button", { name: "Knowledge Graph" }));
    expect(screen.getByText("Temporal Relationships")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Decision Timeline" }));
    expect(
      screen.getByRole("region", { name: "Engineering Decision Timeline" }),
    ).toBeInTheDocument();
    expect(screen.getByText("11 Jun 2023")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Data Sources" }));
    expect(
      screen.getByText("Connected Engineering Sources"),
    ).toBeInTheDocument();

    await user.click(
      screen.getByRole("button", {
        name: /What migration risks were logged in Jira tickets\?/i,
      }),
    );

    await waitFor(() => {
      expect(screen.getByRole("log")).toBeInTheDocument();
    });

    const graphTab = screen.getByRole("tab", { name: "Graph & Citations" });
    await user.click(graphTab);
    expect(graphTab).toHaveAttribute("aria-selected", "true");
  });

  it("displays the original Slack and Jira messages when citations are clicked", async () => {
    const user = userEvent.setup();
    render(<ChronoWorkspace />);

    const originalMessage = screen.getByTestId("original-message");
    expect(originalMessage).toHaveAttribute("data-source", "slack");
    expect(originalMessage).toHaveTextContent("Author: Engineer_A");
    expect(originalMessage).toHaveTextContent("2023-03-14");

    const jiraButtons = screen.getAllByTestId(
      "citation-jira-ops-212-2023-04-06",
    );
    await user.click(jiraButtons[jiraButtons.length - 1]);

    expect(screen.getByTestId("original-message")).toHaveAttribute(
      "data-source",
      "jira",
    );
    expect(screen.getByTestId("original-message")).toHaveTextContent(
      "Author: Engineer_B",
    );
    expect(screen.getByTestId("original-message")).toHaveTextContent(
      "2023-04-06",
    );
  });
});
