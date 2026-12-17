import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  deleteNote,
  deleteTask,
  getNote,
  getTask,
  updateNote,
  updateTask,
  type Note,
  type Task,
  type DayPreference,
  type Priority,
  type TaskStatus,
} from "@/api/inbox";
import { Button } from "@/components/ui/button";
import { Input, Select, Textarea } from "@/components/ui/field";
import { PRIORITIES, STATUSES } from "@/lib/labels";

export function ItemPanel({ type, id, onClose }: { type: "note" | "task"; id: string; onClose: () => void }) {
  const query = useQuery({
    queryKey: [type, id],
    queryFn: (): Promise<Note | Task> => (type === "note" ? getNote(id) : getTask(id)),
  });
  if (query.isPending) return <p className="p-3 text-sm text-muted-foreground">Loading…</p>;
  if (query.error)
    return (
      <p role="alert" className="p-3 text-sm text-destructive">
        Could not load: {query.error.message}
      </p>
    );
  return <Editor initial={query.data} type={type} onClose={onClose} />;
}

function Editor({ initial, type, onClose }: { initial: Note | Task; type: "note" | "task"; onClose: () => void }) {
  const client = useQueryClient();
  const [item, setItem] = useState(initial);
  const [error, setError] = useState<string | null>(null);

  const finish = () => {
    for (const key of ["inbox", "tasks", "focus"]) void client.invalidateQueries({ queryKey: [key] });
    client.removeQueries({ queryKey: [type, item.id] });
    onClose();
  };
  const save = useMutation({
    mutationFn: (): Promise<Note | Task> => (type === "note" ? updateNote(item as Note) : updateTask(item as Task)),
    onSuccess: finish,
    onError: (e) => setError(e.message),
  });
  const remove = useMutation({
    mutationFn: () => (type === "note" ? deleteNote(item as Note) : deleteTask(item as Task)),
    onSuccess: finish,
    onError: (e) => setError(e.message),
  });
  const busy = save.isPending || remove.isPending;

  return (
    <div className="space-y-3 border-t bg-muted/30 p-4">
      <Input
        aria-label="Title"
        value={item.title}
        onChange={(e) => setItem({ ...item, title: e.target.value })}
        disabled={busy}
      />
      <Textarea
        aria-label="Details"
        value={item.body}
        onChange={(e) => setItem({ ...item, body: e.target.value })}
        disabled={busy}
      />
      {type === "note" ? (
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={(item as Note).inbox}
            onChange={(e) => setItem({ ...item, inbox: e.target.checked } as Note)}
            disabled={busy}
          />
          Keep in Inbox
        </label>
      ) : (
        <TaskFields task={item as Task} disabled={busy} onChange={setItem} />
      )}
      {error && (
        <p role="alert" className="text-sm text-destructive">
          Failed: {error}
        </p>
      )}
      <div className="flex gap-2">
        <Button onClick={() => save.mutate()} disabled={busy || !item.title.trim()}>
          Save
        </Button>
        <Button variant="destructive" onClick={() => remove.mutate()} disabled={busy}>
          Delete
        </Button>
        <Button variant="ghost" onClick={onClose}>
          Close
        </Button>
      </div>
    </div>
  );
}

function TaskFields({ task, disabled, onChange }: { task: Task; disabled: boolean; onChange: (task: Task) => void }) {
  const field = "flex flex-col gap-1 text-sm";
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <label className={field}>
        Status
        <Select
          value={task.status}
          onChange={(e) => onChange({ ...task, status: e.target.value as TaskStatus })}
          disabled={disabled}
        >
          {STATUSES.map(([value, name]) => (
            <option key={value} value={value}>
              {name}
            </option>
          ))}
        </Select>
      </label>
      <label className={field}>
        Priority
        <Select
          value={task.priority}
          onChange={(e) => onChange({ ...task, priority: e.target.value as Priority })}
          disabled={disabled}
        >
          {PRIORITIES.map(([value, name]) => (
            <option key={value} value={value}>
              {name}
            </option>
          ))}
        </Select>
      </label>
      <label className={field}>
        Deadline
        <Input
          type="date"
          value={task.due_date ?? ""}
          onChange={(e) => onChange({ ...task, due_date: e.target.value || null })}
          disabled={disabled}
        />
      </label>
      <label className={field}>
        Planned day
        <Input
          type="date"
          value={task.scheduled_date ?? ""}
          onChange={(e) => onChange({ ...task, scheduled_date: e.target.value || null })}
          disabled={disabled}
        />
      </label>
      <label className={field}>
        Preferred day
        <Select
          value={task.day_preference}
          onChange={(e) => onChange({ ...task, day_preference: e.target.value as DayPreference })}
          disabled={disabled}
        >
          <option value="any">Any day</option>
          <option value="weekday">Weekday</option>
          <option value="weekend">Weekend</option>
        </Select>
      </label>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={task.flagged}
          onChange={(e) => onChange({ ...task, flagged: e.target.checked })}
          disabled={disabled}
        />
        Flagged for near-term attention
      </label>
    </div>
  );
}
