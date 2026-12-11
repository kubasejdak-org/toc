import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { InboxPage } from "./InboxPage";

function json(status: number, body: unknown) {
  return { ok: status < 400, status, json: async () => body };
}

const stamp = { created_at: "2026-12-11T10:00:00Z", updated_at: "2026-12-11T10:00:00Z", revision: "r1" };
const item = { id: "c1", type: "capture", title: "Call the plumber", ...stamp };

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <InboxPage />
    </QueryClientProvider>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("InboxPage", () => {
  it("shows an empty state", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(json(200, [])));
    renderPage();
    expect(await screen.findByText("Nothing to review.")).toBeInTheDocument();
  });

  it("lists items with a text label for their type", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(json(200, [item])));
    renderPage();
    expect(await screen.findByText("Call the plumber")).toBeInTheDocument();
    expect(screen.getByText("Capture", { selector: "span" })).toBeInTheDocument();
  });

  it("keeps the typed text when a capture cannot be saved", async () => {
    const fetchMock = vi.fn((_url: string, init?: RequestInit) =>
      init?.method === "POST" ? Promise.reject(new TypeError("offline")) : Promise.resolve(json(200, [])),
    );
    vi.stubGlobal("fetch", fetchMock);
    renderPage();
    const user = userEvent.setup();
    await user.type(screen.getByLabelText("Capture a thought"), "do not lose me");
    await user.click(screen.getByRole("button", { name: "Capture" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Not saved");
    expect(screen.getByLabelText("Capture a thought")).toHaveValue("do not lose me");
  });

  it("keeps the promotion panel and the capture when promotion fails, and retries with the new revision", async () => {
    const calls: { url: string; init?: RequestInit }[] = [];
    let promotions = 0;
    const fetchMock = vi.fn((url: string, init?: RequestInit) => {
      calls.push({ url, init });
      if (url === "/api/inbox") return Promise.resolve(json(200, [item]));
      if (url === "/api/captures/c1" && init?.method === "GET")
        return Promise.resolve(json(200, { id: "c1", body: "Call the plumber", revision: "r1" }));
      if (url.endsWith("/promote")) {
        promotions += 1;
        return Promise.resolve(
          promotions === 1 ? json(500, { detail: "disk", current_revision: "r2" }) : json(200, []),
        );
      }
      return Promise.resolve(json(404, {}));
    });
    vi.stubGlobal("fetch", fetchMock);
    renderPage();
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: /Call the plumber/ }));
    await user.click(await screen.findByRole("button", { name: "Promote" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Your capture is kept");
    expect(screen.getByLabelText("Title")).toHaveValue("Call the plumber");

    await user.click(screen.getByRole("button", { name: "Promote" }));
    await waitFor(() => expect(promotions).toBe(2));
    const sent = calls
      .filter((call) => call.url.endsWith("/promote"))
      .map((call) => (call.init?.headers as Record<string, string>)["If-Match"]);
    expect(sent).toEqual(['"r1"', '"r2"']);
  });
});
