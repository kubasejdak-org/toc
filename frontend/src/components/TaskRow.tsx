import { CalendarDays, ChevronDown } from "lucide-react";
import { useState } from "react";
import type { TaskSummary } from "@/api/inbox";
import { ItemPanel } from "@/components/ItemPanel";
import { Badge, type BadgeVariant } from "@/components/ui/badge";
import { cuesFor } from "@/lib/dates";
import { label, PRIORITIES, STATUSES } from "@/lib/labels";
import { cn } from "@/lib/utils";

const CUE_VARIANT = { overdue: "danger", today: "success", neutral: "warning" } as const;
const PRIORITY_VARIANT: Record<string, BadgeVariant> = { critical: "danger", high: "warning", low: "neutral" };

/** One task with text cues (never colour alone); expands in place for editing. */
export function TaskRow({ task, today }: { task: TaskSummary; today: string }) {
  const [open, setOpen] = useState(false);
  return (
    <li>
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        className="flex w-full flex-col gap-2 px-4 py-3 text-left transition-colors hover:bg-muted/40 md:flex-row md:items-center md:justify-between"
      >
        <span className="min-w-0">
          <span
            className={cn("block truncate font-medium", task.status === "done" && "text-muted-foreground line-through")}
          >
            {task.title}
          </span>
          {task.due_date && (
            <span className="mt-0.5 flex items-center gap-1 text-xs text-muted-foreground">
              <CalendarDays className="size-3" />
              Due {task.due_date}
            </span>
          )}
        </span>
        <span className="flex flex-wrap items-center gap-1.5">
          {cuesFor(task, today).map((cue) => (
            <Badge key={cue.label} variant={CUE_VARIANT[cue.tone]}>
              {cue.label}
            </Badge>
          ))}
          {task.priority !== "normal" && (
            <Badge variant={PRIORITY_VARIANT[task.priority]}>{label(PRIORITIES, task.priority)} priority</Badge>
          )}
          <Badge variant={task.status === "done" ? "success" : task.status === "in_progress" ? "info" : "neutral"}>
            {label(STATUSES, task.status)}
          </Badge>
          <ChevronDown className={cn("size-4 text-muted-foreground transition-transform", open && "rotate-180")} />
        </span>
      </button>
      {open && <ItemPanel type="task" id={task.id} onClose={() => setOpen(false)} />}
    </li>
  );
}
