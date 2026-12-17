import { request } from "./client";
import type { Priority, TaskStatus, TaskSummary } from "./inbox";

export interface TaskFilters {
  statuses: TaskStatus[];
  priorities: Priority[];
  includeDone: boolean;
}

export interface Focus {
  overdue: TaskSummary[];
  due_today: TaskSummary[];
  scheduled_today: TaskSummary[];
  flagged: TaskSummary[];
}

export function listTasks({ statuses, priorities, includeDone }: TaskFilters) {
  const params = new URLSearchParams();
  statuses.forEach((s) => params.append("status", s));
  priorities.forEach((p) => params.append("priority", p));
  if (includeDone) params.set("include_done", "true");
  return request<TaskSummary[]>(`/tasks?${params}`);
}

export const getFocus = (today: string) => request<Focus>(`/focus?today=${today}`);
