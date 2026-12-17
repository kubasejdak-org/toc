import { useQuery } from "@tanstack/react-query";
import type { TaskSummary } from "@/api/inbox";
import { getFocus, type Focus } from "@/api/tasks";
import { TaskRow } from "@/components/TaskRow";
import { localDay } from "@/lib/dates";

const SECTIONS: [keyof Focus, string][] = [
  ["overdue", "Overdue"],
  ["due_today", "Due today"],
  ["scheduled_today", "Scheduled today"],
  ["flagged", "Flagged"],
];

export function FocusPage() {
  const today = localDay();
  const focus = useQuery({ queryKey: ["focus", today], queryFn: () => getFocus(today) });
  const empty = focus.data && SECTIONS.every(([key]) => focus.data[key].length === 0);

  return (
    <section className="mx-auto max-w-2xl space-y-6 p-4">
      <h1 className="text-2xl font-semibold">Focus</h1>
      {focus.isPending && <p className="text-sm text-muted-foreground">Loading…</p>}
      {focus.error && (
        <p role="alert" className="text-sm text-destructive">
          Could not load Focus: {focus.error.message}
        </p>
      )}
      {empty && <p className="text-sm text-muted-foreground">Nothing needs your attention today.</p>}
      {focus.data &&
        SECTIONS.map(([key, name]) => {
          const tasks: TaskSummary[] = focus.data[key];
          if (tasks.length === 0) return null;
          return (
            <div key={key}>
              <h2 className="mb-2 text-lg font-medium">{name}</h2>
              <ul className="space-y-2">
                {tasks.map((task) => (
                  <TaskRow key={task.id} task={task} today={today} />
                ))}
              </ul>
            </div>
          );
        })}
    </section>
  );
}
