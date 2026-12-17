import type { TaskSummary } from "@/api/inbox";

/** The owner's local calendar day as YYYY-MM-DD; the server never guesses a time zone. */
export function localDay(date = new Date()): string {
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

export interface Cue {
  label: string;
  tone: "overdue" | "today" | "neutral";
}

/** Text cues for a task. Completed tasks never show as overdue. */
export function cuesFor(task: TaskSummary, today: string): Cue[] {
  const cues: Cue[] = [];
  if (task.status !== "done") {
    if (task.due_date && task.due_date < today) cues.push({ label: "Overdue", tone: "overdue" });
    if (task.due_date === today) cues.push({ label: "Due today", tone: "today" });
    if (task.scheduled_date === today) cues.push({ label: "Scheduled today", tone: "today" });
  }
  if (task.flagged) cues.push({ label: "⚑ Flagged", tone: "neutral" });
  return cues;
}
