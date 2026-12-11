import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AUTOSAVE_DELAY_MS, RETRY_DELAY_MS, ScratchpadEditor } from "./ScratchpadEditor";

const initial = { body: "", updated_at: null, revision: "new" };

function json(status: number, body: unknown) {
  return { ok: status < 400, status, json: async () => body };
}

beforeEach(() => {
  vi.useFakeTimers();
  localStorage.clear();
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

async function type(text: string) {
  fireEvent.change(screen.getByLabelText("Scratchpad"), { target: { value: text } });
}

describe("ScratchpadEditor", () => {
  it("saves automatically after typing and reports Saved", async () => {
    const fetchMock = vi.fn().mockResolvedValue(json(200, { body: "hello", updated_at: null, revision: "r1" }));
    vi.stubGlobal("fetch", fetchMock);
    render(<ScratchpadEditor initial={initial} />);
    await type("hello");
    expect(screen.getByTestId("save-state")).toHaveTextContent("Unsaved");
    await act(() => vi.advanceTimersByTimeAsync(AUTOSAVE_DELAY_MS));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0][1].headers["If-Match"]).toBe('"new"');
    expect(screen.getByTestId("save-state")).toHaveTextContent("Saved");
    expect(localStorage.getItem("toc.scratchpad.draft")).toBeNull();
  });

  it("shows a failure during an outage, keeps the draft, and recovers when the server returns", async () => {
    const fetchMock = vi.fn().mockRejectedValue(new TypeError("offline"));
    vi.stubGlobal("fetch", fetchMock);
    render(<ScratchpadEditor initial={initial} />);
    await type("important");
    await act(() => vi.advanceTimersByTimeAsync(AUTOSAVE_DELAY_MS));
    expect(screen.getByTestId("save-state")).toHaveTextContent("Not saved");
    expect(screen.getByLabelText("Scratchpad")).toHaveValue("important");
    expect(localStorage.getItem("toc.scratchpad.draft")).toBe("important");

    fetchMock.mockResolvedValue(json(200, { body: "important", updated_at: null, revision: "r1" }));
    await act(() => vi.advanceTimersByTimeAsync(RETRY_DELAY_MS));
    expect(screen.getByTestId("save-state")).toHaveTextContent("Saved");
  });

  it("stops and keeps both versions on a conflict instead of overwriting", async () => {
    const fetchMock = vi.fn().mockResolvedValue(json(412, { detail: "changed", current_revision: "other" }));
    vi.stubGlobal("fetch", fetchMock);
    render(<ScratchpadEditor initial={initial} />);
    await type("mine");
    await act(() => vi.advanceTimersByTimeAsync(AUTOSAVE_DELAY_MS));
    expect(screen.getByTestId("save-state")).toHaveTextContent("Changed elsewhere");
    expect(screen.getByLabelText("Scratchpad")).toHaveValue("mine");
    await act(() => vi.advanceTimersByTimeAsync(RETRY_DELAY_MS * 2));
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("restores an unsaved draft left in this browser", () => {
    localStorage.setItem("toc.scratchpad.draft", "left over");
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(json(200, initial)));
    render(<ScratchpadEditor initial={initial} />);
    expect(screen.getByLabelText("Scratchpad")).toHaveValue("left over");
  });
});
