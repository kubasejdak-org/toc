import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import type { Priority, TaskStatus } from "@/api/inbox";
import { listTasks } from "@/api/tasks";
import { Chip } from "@/components/Chip";
import { ListSkeleton } from "@/components/ListSkeleton";
import { QueryError } from "@/components/QueryError";
import { EmptyState, ListCard } from "@/components/ListCard";
import { PageHeader } from "@/components/PageHeader";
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
    <>
      <PageHeader
        title="Tasks"
        subtitle="Open tasks by default. Pick statuses or priorities to narrow the list."
        aside={tasks.data && `${tasks.data.length} ${tasks.data.length === 1 ? "task" : "tasks"}`}
      />

      <div className="mb-5 space-y-3 rounded-xl border bg-card p-4 shadow-xs">
        <div role="group" aria-label="Status" className="flex flex-wrap items-center gap-2">
          <span className="w-16 text-xs font-medium text-muted-foreground">Status</span>
          {STATUSES.map(([value, name]) => (
            <Chip key={value} pressed={statuses.includes(value)} onClick={() => setStatuses(toggle(statuses, value))}>
              {name}
            </Chip>
          ))}
        </div>
        <div role="group" aria-label="Priority" className="flex flex-wrap items-center gap-2">
          <span className="w-16 text-xs font-medium text-muted-foreground">Priority</span>
          {PRIORITIES.map(([value, name]) => (
            <Chip
              key={value}
              pressed={priorities.includes(value)}
              onClick={() => setPriorities(toggle(priorities, value))}
            >
              {name}
            </Chip>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <span className="w-16 text-xs font-medium text-muted-foreground">Show</span>
          <Chip pressed={includeDone} onClick={() => setIncludeDone(!includeDone)}>
            Include completed tasks
          </Chip>
        </div>
      </div>

      {tasks.isPending && <ListSkeleton />}
      {tasks.error && (
        <QueryError title="Could not load tasks" error={tasks.error} onRetry={() => void tasks.refetch()} />
      )}
      {tasks.data?.length === 0 && <EmptyState>No tasks match.</EmptyState>}
      {tasks.data && tasks.data.length > 0 && (
        <ListCard>
          {tasks.data.map((task) => (
            <TaskRow key={task.id} task={task} today={today} />
          ))}
        </ListCard>
      )}
    </>
  );
}
