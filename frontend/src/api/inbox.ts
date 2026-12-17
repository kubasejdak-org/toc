import { request } from "./client";

export type TaskStatus = "inbox" | "to_refine" | "backlog" | "in_progress" | "done";
export type TargetType = "note" | "task";

export interface InboxItem {
  id: string;
  type: "capture" | TargetType;
  title: string;
  created_at: string;
  updated_at: string;
  revision: string;
}

export interface Capture {
  id: string;
  body: string;
  revision: string;
}

export interface Note {
  id: string;
  title: string;
  body: string;
  inbox: boolean;
  revision: string;
}

export type Priority = "low" | "normal" | "high" | "critical";
export type DayPreference = "any" | "weekday" | "weekend";

export interface TaskSummary {
  id: string;
  title: string;
  status: TaskStatus;
  priority: Priority;
  due_date: string | null;
  scheduled_date: string | null;
  day_preference: DayPreference;
  flagged: boolean;
  revision: string;
}

export interface Task extends TaskSummary {
  body: string;
}

export interface PromotionTarget {
  type: TargetType;
  title: string;
  body?: string;
}

export const listInbox = () => request<InboxItem[]>("/inbox");
export const createCapture = (body: string) => request<Capture>("/captures", { method: "POST", body: { body } });
export const getCapture = (id: string) => request<Capture>(`/captures/${id}`);
export const updateCapture = (id: string, body: string, revision: string) =>
  request<Capture>(`/captures/${id}`, { method: "PUT", body: { body }, revision });
export const deleteCapture = (id: string, revision: string) =>
  request<void>(`/captures/${id}`, { method: "DELETE", revision });
export const promoteCapture = (id: string, targets: PromotionTarget[], revision: string) =>
  request<{ id: string; type: TargetType }[]>(`/captures/${id}/promote`, {
    method: "POST",
    body: { targets },
    revision,
  });

export const createNote = (title: string) => request<Note>("/notes", { method: "POST", body: { title, inbox: true } });
export const getNote = (id: string) => request<Note>(`/notes/${id}`);
export const updateNote = (note: Note) =>
  request<Note>(`/notes/${note.id}`, {
    method: "PUT",
    body: { title: note.title, body: note.body, inbox: note.inbox },
    revision: note.revision,
  });
export const deleteNote = (note: Note) =>
  request<void>(`/notes/${note.id}`, { method: "DELETE", revision: note.revision });

export const createTask = (title: string) => request<Task>("/tasks", { method: "POST", body: { title } });
export const getTask = (id: string) => request<Task>(`/tasks/${id}`);
export const updateTask = (task: Task) =>
  request<Task>(`/tasks/${task.id}`, {
    method: "PUT",
    body: {
      title: task.title,
      body: task.body,
      status: task.status,
      priority: task.priority,
      due_date: task.due_date,
      scheduled_date: task.scheduled_date,
      day_preference: task.day_preference,
      flagged: task.flagged,
    },
    revision: task.revision,
  });
export const deleteTask = (task: Task) =>
  request<void>(`/tasks/${task.id}`, { method: "DELETE", revision: task.revision });
