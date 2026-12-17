import { describe, expect, it } from "vitest";
import type { TaskSummary } from "@/api/inbox";
import { cuesFor, localDay } from "./dates";

const base: TaskSummary = {
  id: "1",
  title: "t",
  status: "backlog",
  priority: "normal",
  due_date: null,
  scheduled_date: null,
  day_preference: "any",
  flagged: false,
  revision: "r",
};
const labels = (task: TaskSummary) => cuesFor(task, "2026-12-11").map((cue) => cue.label);

describe("cuesFor", () => {
  it("marks past deadlines overdue and today's as due today", () => {
    expect(labels({ ...base, due_date: "2026-12-10" })).toEqual(["Overdue"]);
    expect(labels({ ...base, due_date: "2026-12-11" })).toEqual(["Due today"]);
    expect(labels({ ...base, due_date: "2026-12-12" })).toEqual([]);
  });

  it("never marks a completed task overdue or due today", () => {
    expect(labels({ ...base, status: "done", due_date: "2026-12-10" })).toEqual([]);
    expect(labels({ ...base, status: "done", due_date: "2026-12-11", scheduled_date: "2026-12-11" })).toEqual([]);
  });

  it("shows scheduled and flagged states as text", () => {
    expect(labels({ ...base, scheduled_date: "2026-12-11", flagged: true })).toEqual(["Scheduled today", "⚑ Flagged"]);
  });
});

describe("localDay", () => {
  it("formats the local calendar day", () => {
    expect(localDay(new Date(2026, 0, 5, 23, 59))).toBe("2026-01-05");
  });
});
