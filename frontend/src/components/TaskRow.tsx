import { useState } from "react";
import type { TaskSummary } from "@/api/inbox";
import { ItemPanel } from "@/components/ItemPanel";
import { cn } from "@/lib/utils";
import { cuesFor } from "@/lib/dates";
import { label, PRIORITIES, STATUSES } from "@/lib/labels";

const TONES = {
  overdue: "border-red-600 text-red-700 dark:text-red-400",
  today: "border-green-600 text-green-700 dark:text-green-400",
  neutral: "",
};

/** One task with text cues (never colour alone); expands in place for editing. */
export function TaskRow({ task, today }: { task: TaskSummary; today: string }) {
  const [open, setOpen] = useState(false);
  return (
    <li className="rounded-lg border">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        className="flex w-full flex-col gap-1 p-3 text-left"
      >
        <span className={cn("truncate", task.status === "done" && "text-muted-foreground line-through")}>
          {task.title}
        </span>
        <span className="flex flex-wrap gap-1.5 text-xs">
          <span className="rounded border px-1.5 py-0.5">{label(STATUSES, task.status)}</span>
          <span className="rounded border px-1.5 py-0.5">{label(PRIORITIES, task.priority)} priority</span>
          {task.due_date && <span className="rounded border px-1.5 py-0.5">Due {task.due_date}</span>}
          {cuesFor(task, today).map((cue) => (
            <span key={cue.label} className={cn("rounded border px-1.5 py-0.5 font-medium", TONES[cue.tone])}>
              {cue.label}
            </span>
          ))}
        </span>
      </button>
      {open && <ItemPanel type="task" id={task.id} onClose={() => setOpen(false)} />}
    </li>
  );
}
