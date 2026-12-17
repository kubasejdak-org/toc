import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import type { Priority, TaskStatus } from "@/api/inbox";
import { listTasks } from "@/api/tasks";
import { TaskRow } from "@/components/TaskRow";
import { localDay } from "@/lib/dates";
import { PRIORITIES, STATUSES } from "@/lib/labels";

function toggle<T>(list: T[], value: T): T[] {
  return list.includes(value) ? list.filter((item) => item !== value) : [...list, value];
}

export function TasksPage() {
  const [statuses, setStatuses] = useState<TaskStatus[]>([]);
  const [priorities, setPriorities] = useState<Priority[]>([]);
  const [includeDone, setIncludeDone] = useState(false);
  const filters = { statuses, priorities, includeDone };
  const tasks = useQuery({ queryKey: ["tasks", filters], queryFn: () => listTasks(filters) });
  const today = localDay();

  return (
    <section className="mx-auto max-w-2xl space-y-4 p-4">
      <h1 className="text-2xl font-semibold">Tasks</h1>
      <fieldset className="space-y-2">
        <legend className="text-sm font-medium">Status (none selected: all open)</legend>
        <div className="flex flex-wrap gap-3 text-sm">
          {STATUSES.map(([value, name]) => (
            <label key={value} className="flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={statuses.includes(value)}
                onChange={() => setStatuses(toggle(statuses, value))}
              />
              {name}
            </label>
          ))}
        </div>
      </fieldset>
      <fieldset className="space-y-2">
        <legend className="text-sm font-medium">Priority</legend>
        <div className="flex flex-wrap gap-3 text-sm">
          {PRIORITIES.map(([value, name]) => (
            <label key={value} className="flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={priorities.includes(value)}
                onChange={() => setPriorities(toggle(priorities, value))}
              />
              {name}
            </label>
          ))}
        </div>
      </fieldset>
      <label className="flex items-center gap-1.5 text-sm">
        <input type="checkbox" checked={includeDone} onChange={(e) => setIncludeDone(e.target.checked)} />
        Include completed tasks
      </label>

      {tasks.isPending && <p className="text-sm text-muted-foreground">Loading…</p>}
      {tasks.error && (
        <p role="alert" className="text-sm text-destructive">
          Could not load tasks: {tasks.error.message}
        </p>
      )}
      {tasks.data?.length === 0 && <p className="text-sm text-muted-foreground">No tasks match.</p>}
      <ul className="space-y-2">
        {tasks.data?.map((task) => (
          <TaskRow key={task.id} task={task} today={today} />
        ))}
      </ul>
    </section>
  );
}
