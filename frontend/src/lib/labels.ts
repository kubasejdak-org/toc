import type { Priority, TaskStatus } from "@/api/inbox";

export const STATUSES: [TaskStatus, string][] = [
  ["inbox", "Inbox"],
  ["to_refine", "To Refine"],
  ["backlog", "Backlog"],
  ["in_progress", "In Progress"],
  ["done", "Done"],
];

export const PRIORITIES: [Priority, string][] = [
  ["low", "Low"],
  ["normal", "Normal"],
  ["high", "High"],
  ["critical", "Critical"],
];

export const label = (pairs: [string, string][], value: string) => pairs.find(([v]) => v === value)?.[1] ?? value;
