import { describe, expect, it } from "vitest";

import { runningRelease, versionLabel } from "@/lib/changelog";

describe("versionLabel", () => {
  it.each([
    ["1.12.7", "v1.12.7"],
    ["1.12.7-dirty", "v1.12.7-dirty"],
    ["1.12.7+43 (1234567)", "v1.12.7-43-g1234567"],
    ["1.12.7+43 (1234567)-dirty", "v1.12.7-43-g1234567-dirty"],
    ["1a2b3c4", "1a2b3c4"],
    ["1a2b3c4-dirty", "1a2b3c4-dirty"],
    ["0.1.0+unknown", "v0.1.0+unknown"],
  ])("shows %s as %s", (version, label) => {
    expect(versionLabel(version)).toBe(label);
  });
});

const release = (version: string, unreleased = false) => ({ version, date: null, unreleased, groups: [] });

describe("runningRelease", () => {
  it("finds the release the build was made from", () => {
    const changelog = {
      current: "0.2.0",
      current_release: "0.2.0",
      releases: [release("Unreleased", true), release("0.2.0")],
    };
    expect(runningRelease(changelog)?.version).toBe("0.2.0");
  });

  it("falls back to Unreleased for builds after the latest release", () => {
    const changelog = {
      current: "0.2.0+3 (abc1234)",
      current_release: null,
      releases: [release("Unreleased", true), release("0.2.0")],
    };
    expect(runningRelease(changelog)?.version).toBe("Unreleased");
  });
});
