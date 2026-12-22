import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { DecisionTimeline } from "@/components/timeline/DecisionTimeline";
import {
  DEFAULT_TIMELINE_DATASET,
  sortTimelineEvents,
} from "@/data/timelineData";

describe("DecisionTimeline", () => {
  it("sorts timeline events chronologically regardless of input order", () => {
    const asc = sortTimelineEvents(DEFAULT_TIMELINE_DATASET.events, "asc");
    expect(asc.map((e) => e.date)).toEqual([
      "2023-03-14",
      "2023-04-06",
      "2023-06-11",
    ]);

    const desc = sortTimelineEvents(DEFAULT_TIMELINE_DATASET.events, "desc");
    expect(desc.map((e) => e.date)).toEqual([
      "2023-06-11",
      "2023-04-06",
      "2023-03-14",
    ]);
  });

  it("displays March, April, and June 2023 events chronologically with person, event, and technology", () => {
    render(<DecisionTimeline dataset={DEFAULT_TIMELINE_DATASET} />);

    expect(
      screen.getByRole("region", { name: "Engineering Decision Timeline" }),
    ).toBeInTheDocument();
    expect(screen.getByText("3 events")).toBeInTheDocument();

    const list = screen.getByRole("list", {
      name: "Chronological decision events",
    });
    const items = within(list).getAllByRole("listitem");
    expect(items).toHaveLength(3);

    // Chronological order: March -> April -> June 2023
    expect(items[0]).toHaveTextContent("14 Mar 2023");
    expect(items[0]).toHaveTextContent("Engineer_A");
    expect(items[0]).toHaveTextContent("AWS");
    expect(items[0]).toHaveTextContent("GCP");

    expect(items[1]).toHaveTextContent("06 Apr 2023");
    expect(items[1]).toHaveTextContent("Engineer_B");
    expect(items[1]).toHaveTextContent("downtime and team retraining risks");

    expect(items[2]).toHaveTextContent("11 Jun 2023");
    expect(items[2]).toHaveTextContent("Engineer_C");
    expect(items[2]).toHaveTextContent("Terraform");
  });

  it("supports toggling chronological order, filtering by technology, and selecting citations", async () => {
    const user = userEvent.setup();
    const onSelectCitationId = vi.fn();

    render(
      <DecisionTimeline
        dataset={DEFAULT_TIMELINE_DATASET}
        onSelectCitationId={onSelectCitationId}
        expanded
      />,
    );

    // Reverse sort order to Newest First
    await user.click(screen.getByRole("button", { name: "Sort newest first" }));
    const list = screen.getByRole("list", {
      name: "Chronological decision events",
    });
    let items = within(list).getAllByRole("listitem");
    expect(items[0]).toHaveTextContent("11 Jun 2023");
    expect(items[2]).toHaveTextContent("14 Mar 2023");

    // Click an event to select its citation
    await user.click(
      within(items[2]).getByRole("button"),
    );
    expect(onSelectCitationId).toHaveBeenCalledWith("slack-infra-2023-03-14");

    // Filter by Terraform technology
    await user.click(screen.getByRole("button", { name: "Terraform" }));
    items = within(list).getAllByRole("listitem");
    expect(items).toHaveLength(1);
    expect(items[0]).toHaveTextContent("Engineer_C");
    expect(items[0]).toHaveTextContent("11 Jun 2023");

    await user.click(screen.getByRole("button", { name: "All Tech" }));
    expect(within(list).getAllByRole("listitem")).toHaveLength(3);
  });
});
