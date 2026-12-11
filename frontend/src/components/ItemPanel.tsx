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
  type TaskStatus,
} from "@/api/inbox";
import { Button } from "@/components/ui/button";
import { Input, Select, Textarea } from "@/components/ui/field";

const STATUSES: [TaskStatus, string][] = [
  ["inbox", "Inbox"],
  ["to_refine", "To Refine"],
  ["backlog", "Backlog"],
  ["in_progress", "In Progress"],
  ["done", "Done"],
];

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
    void client.invalidateQueries({ queryKey: ["inbox"] });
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
    <div className="space-y-3 border-t p-3">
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
        <label className="flex items-center gap-2 text-sm">
          Status
          <Select
            value={(item as Task).status}
            onChange={(e) => setItem({ ...item, status: e.target.value as TaskStatus } as Task)}
            disabled={busy}
            className="w-40"
          >
            {STATUSES.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </Select>
        </label>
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
