import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { FocusPage } from "./FocusPage";
import { TasksPage } from "./TasksPage";

function json(body: unknown) {
  return { ok: true, status: 200, json: async () => body };
}
const task = {
  id: "t1",
  title: "Pay rent",
  status: "backlog",
  priority: "high",
  due_date: "2000-01-01",
  scheduled_date: null,
  day_preference: "any",
  flagged: false,
  revision: "r",
};

function renderPage(page: React.ReactNode) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(<QueryClientProvider client={client}>{page}</QueryClientProvider>);
}

afterEach(() => vi.unstubAllGlobals());

describe("TasksPage", () => {
  it("shows tasks with text cues and requests filters from the server", async () => {
    const fetchMock = vi.fn().mockResolvedValue(json([task]));
    vi.stubGlobal("fetch", fetchMock);
    renderPage(<TasksPage />);
    expect(await screen.findByText("Pay rent")).toBeInTheDocument();
    expect(screen.getByText("Overdue")).toBeInTheDocument();
    expect(screen.getByText("High priority")).toBeInTheDocument();

    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Backlog" }));
    await user.click(screen.getByRole("button", { name: "Critical" }));
    await user.click(screen.getByRole("button", { name: "Include completed tasks" }));
    await waitFor(() => {
      const urls = fetchMock.mock.calls.map((call) => call[0] as string);
      expect(urls.at(-1)).toBe("/api/tasks?status=backlog&priority=critical&include_done=true");
    });
  });

  it("shows an empty state", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(json([])));
    renderPage(<TasksPage />);
    expect(await screen.findByText("No tasks match.")).toBeInTheDocument();
  });
});

describe("FocusPage", () => {
  it("groups tasks and sends the local day", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(json({ overdue: [task], due_today: [], scheduled_today: [], flagged: [] }));
    vi.stubGlobal("fetch", fetchMock);
    renderPage(<FocusPage />);
    expect(await screen.findByRole("heading", { name: /^Overdue/ })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /^Due today/ })).not.toBeInTheDocument();
    expect(fetchMock.mock.calls[0][0]).toMatch(/^\/api\/focus\?today=\d{4}-\d{2}-\d{2}$/);
  });

  it("says when nothing needs attention", async () => {
    const empty = { overdue: [], due_today: [], scheduled_today: [], flagged: [] };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(json(empty)));
    renderPage(<FocusPage />);
    expect(await screen.findByText("Nothing needs your attention today.")).toBeInTheDocument();
  });
});
