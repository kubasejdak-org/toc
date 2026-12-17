import { useQuery } from "@tanstack/react-query";

import { request } from "@/api/client";

export interface ChangeGroup {
  title: string;
  items: string[];
}

export interface Release {
  /** `1.2.3` or `Unreleased`. */
  version: string;
  /** `YYYY-MM-DD`. */
  date: string | null;
  unreleased: boolean;
  groups: ChangeGroup[];
}

export interface Changelog {
  /** The running version as shown in the UI. */
  current: string;
  /** The release the running build was made from; `null` for builds after the last tag (Unreleased applies). */
  current_release: string | null;
  releases: Release[];
}

/** Read only while the dialog is open. */
export function useChangelog(enabled: boolean) {
  return useQuery({
    queryKey: ["changelog"],
    queryFn: () => request<Changelog>("/changelog"),
    enabled,
    staleTime: Infinity,
  });
}

/**
 * The version as `git describe` prints it: `0.3.0` → `v0.3.0`, `0.3.0+12 (1a2b3c4)-dirty` → `v0.3.0-12-g1a2b3c4-dirty`.
 * A bare commit (`1a2b3c4-dirty`) and `0.1.0+unknown` are shown as they are.
 */
export function versionLabel(version: string): string {
  const described = /^(\d+\.[^+\s]*)\+(\d+) \(([0-9a-f]+)\)(-dirty)?$/.exec(version);
  if (described) return `v${described[1]}-${described[2]}-g${described[3]}${described[4] ?? ""}`;
  return /^\d+\./.test(version) ? `v${version}` : version;
}

/** The release section that describes the running build, if the changelog has one. */
export function runningRelease(changelog: Changelog): Release | undefined {
  return changelog.releases.find((release) =>
    changelog.current_release ? release.version === changelog.current_release : release.unreleased,
  );
}
