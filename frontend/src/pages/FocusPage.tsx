import { useQuery } from "@tanstack/react-query";
import { getFocus, type Focus } from "@/api/tasks";
import { ListSkeleton } from "@/components/ListSkeleton";
import { QueryError } from "@/components/QueryError";
import { EmptyState, ListCard } from "@/components/ListCard";
import { PageHeader, SectionTitle } from "@/components/PageHeader";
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
  const date = new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" });

  return (
    <>
      <PageHeader title="Focus" subtitle={`What needs your attention today, ${date}.`} />
      {focus.isPending && <ListSkeleton />}
      {focus.error && (
        <QueryError title="Could not load Focus" error={focus.error} onRetry={() => void focus.refetch()} />
      )}
      {empty && <EmptyState>Nothing needs your attention today.</EmptyState>}
      <div className="space-y-6">
        {focus.data &&
          SECTIONS.map(([key, name]) => {
            const tasks = focus.data[key];
            if (tasks.length === 0) return null;
            return (
              <section key={key}>
                <SectionTitle title={name} count={tasks.length} />
                <ListCard>
                  {tasks.map((task) => (
                    <TaskRow key={task.id} task={task} today={today} />
                  ))}
                </ListCard>
              </section>
            );
          })}
      </div>
    </>
  );
}
