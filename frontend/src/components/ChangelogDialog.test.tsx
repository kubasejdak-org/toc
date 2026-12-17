import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { VersionButton } from "./VersionButton";

const CHANGELOG = {
  current: "0.2.0+3 (abc1234)",
  current_release: null,
  releases: [
    { version: "Unreleased", date: null, unreleased: true, groups: [{ title: "Added", items: ["A `code` span."] }] },
    { version: "0.2.0", date: "2026-10-06", unreleased: false, groups: [{ title: "Fixed", items: ["Something."] }] },
  ],
};

function renderButton() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <VersionButton version="0.2.0+3 (abc1234)" />
    </QueryClientProvider>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("ChangelogDialog", () => {
  it("shows the version as git describe prints it and opens the changelog", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => CHANGELOG }));
    renderButton();
    await userEvent.click(screen.getByRole("button", { name: /v0\.2\.0-3-gabc1234/ }));

    expect(await screen.findByText("Changes since the latest release.")).toBeInTheDocument();
    expect(screen.getByText("code")).toBeInTheDocument();
    expect(screen.getByText("2026-10-06")).toBeInTheDocument();
  });

  it("marks the section of the running version", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => CHANGELOG }));
    renderButton();
    await userEvent.click(screen.getByRole("button"));

    expect(await screen.findByText("Your version")).toBeInTheDocument();
  });

  it("says so when there is no changelog", async () => {
    const empty = { ...CHANGELOG, releases: [] };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => empty }));
    renderButton();
    await userEvent.click(screen.getByRole("button"));

    expect(await screen.findByText("No changelog is available for this build.")).toBeInTheDocument();
  });

  it("shows an error with a retry when loading fails", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
    renderButton();
    await userEvent.click(screen.getByRole("button"));

    expect(await screen.findByRole("alert")).toHaveTextContent("could not be loaded");
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });
});
