import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Citation } from "@/components/chat/Citation";
import {
  CITATION_SOURCE_NAMES,
  formatCitationDate,
  getSampleCitationById,
  getSampleCitationsBySource,
  SAMPLE_CITATIONS,
} from "@/data/sampleCitations";

describe("Citation component and sample citation data", () => {
  it("renders a clickable pill with source, optional date, and message ID", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    const sample = SAMPLE_CITATIONS[0];

    render(
      <Citation
        citation={sample}
        isSelected
        onSelect={onSelect}
        showSourceType
        showDate
        showReference
        showMessageId
      />,
    );

    const button = screen.getByTestId(`citation-${sample.id}`);
    expect(button).toHaveAttribute("aria-pressed", "true");
    expect(button).toHaveAttribute("data-selected", "true");
    expect(button).toHaveAttribute("data-source", "slack");
    expect(button).toHaveTextContent("Slack");
    expect(button).toHaveTextContent("Slack #infra, 14 Mar");
    expect(button).toHaveTextContent("Selected");
    expect(button).toHaveTextContent("#infra");
    expect(button).toHaveTextContent("2023-03-14");
    expect(button).toHaveTextContent("slack-infra-2023-03-14");
    expect(button).toHaveAttribute(
      "title",
      "Slack · #infra · 2023-03-14 · ID: slack-infra-2023-03-14",
    );

    await user.click(button);
    expect(onSelect).toHaveBeenCalledWith(sample);
  });

  it("renders a non-interactive pill when no click handler is provided", () => {
    const sample = SAMPLE_CITATIONS[1];
    render(<Citation citation={sample} size="sm" />);

    const pill = screen.getByTestId(`citation-${sample.id}`);
    expect(pill.tagName).toBe("SPAN");
    expect(pill).toHaveTextContent("Jira OPS-212");
  });

  it("renders detailed card variant with source name, timestamp, excerpt, and message ID", () => {
    const sample = getSampleCitationById("github-pr-88-2023-06-11");
    expect(sample).toBeDefined();

    render(<Citation citation={sample!} variant="card" showMessageId />);

    const card = screen.getByTestId(`citation-card-${sample!.id}`);
    expect(card).toHaveTextContent(CITATION_SOURCE_NAMES.github);
    expect(card).toHaveTextContent("GitHub PR #88");
    expect(card).toHaveTextContent("2023-06-11 18:05 UTC");
    expect(card).toHaveTextContent("Author: Engineer_C");
    expect(card).toHaveTextContent("github-pr-88-2023-06-11");
    expect(card).toHaveTextContent(sample!.excerpt);
  });

  it("provides consistent sample citation records across Slack, Jira, and GitHub", () => {
    expect(formatCitationDate("2023-04-06 15:18 UTC")).toBe("2023-04-06");
    expect(getSampleCitationsBySource("slack").length).toBeGreaterThanOrEqual(2);
    expect(getSampleCitationsBySource("jira").length).toBeGreaterThanOrEqual(2);
    expect(getSampleCitationsBySource("github").length).toBeGreaterThanOrEqual(3);

    const uniqueIds = new Set(SAMPLE_CITATIONS.map((item) => item.id));
    expect(uniqueIds.size).toBe(SAMPLE_CITATIONS.length);
  });
});
