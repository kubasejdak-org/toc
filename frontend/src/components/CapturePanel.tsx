import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { ApiError } from "@/api/client";
import {
  deleteCapture,
  getCapture,
  promoteCapture,
  updateCapture,
  type PromotionTarget,
  type TargetType,
} from "@/api/inbox";
import { Button } from "@/components/ui/button";
import { Input, Select, Textarea } from "@/components/ui/field";

interface Draft extends PromotionTarget {
  key: number;
}

function firstLine(text: string) {
  return (text.split("\n").find((line) => line.trim()) ?? "").trim().slice(0, 80);
}

/** Revisit a capture: edit its text, delete it, or turn it into one or more notes and tasks. */
export function CapturePanel({ id, onClose }: { id: string; onClose: () => void }) {
  const query = useQuery({ queryKey: ["capture", id], queryFn: () => getCapture(id) });
  if (query.isPending) return <p className="p-3 text-sm text-muted-foreground">Loading…</p>;
  if (query.error)
    return (
      <p role="alert" className="p-3 text-sm text-destructive">
        Could not load: {query.error.message}
      </p>
    );
  return <Loaded id={id} initialText={query.data.body} initialRevision={query.data.revision} onClose={onClose} />;
}

function Loaded({
  id,
  initialText,
  initialRevision,
  onClose,
}: {
  id: string;
  initialText: string;
  initialRevision: string;
  onClose: () => void;
}) {
  const client = useQueryClient();
  const [text, setText] = useState(initialText);
  // A failed promotion changes the capture's revision; the server reports the new one so a retry can proceed.
  const [revision, setRevision] = useState(initialRevision);
  const [next, setNext] = useState(2);
  const [targets, setTargets] = useState<Draft[]>([
    { key: 1, type: "note", title: firstLine(initialText), body: initialText },
  ]);
  const [error, setError] = useState<string | null>(null);

  const finish = () => {
    void client.invalidateQueries({ queryKey: ["inbox"] });
    client.removeQueries({ queryKey: ["capture", id] });
    onClose();
  };
  const fail = (e: Error) => {
    setError(e.message);
    if (e instanceof ApiError && e.currentRevision) setRevision(e.currentRevision);
  };

  const save = useMutation({
    mutationFn: () => updateCapture(id, text, revision),
    onSuccess: (capture) => {
      setRevision(capture.revision);
      setError(null);
      void client.invalidateQueries({ queryKey: ["inbox"] });
    },
    onError: fail,
  });
  const remove = useMutation({ mutationFn: () => deleteCapture(id, revision), onSuccess: finish, onError: fail });
  const promote = useMutation({
    mutationFn: () =>
      promoteCapture(
        id,
        targets.map(({ type, title, body }) => ({ type, title, body })),
        revision,
      ),
    onSuccess: finish,
    onError: fail,
  });

  const busy = save.isPending || remove.isPending || promote.isPending;
  const update = (key: number, change: Partial<Draft>) =>
    setTargets((all) => all.map((t) => (t.key === key ? { ...t, ...change } : t)));
  const canPromote = targets.length > 0 && targets.every((t) => t.title.trim());

  return (
    <div className="space-y-4 border-t bg-muted/30 p-4">
      <div className="space-y-2">
        <label className="text-sm font-medium" htmlFor={`text-${id}`}>
          Captured text
        </label>
        <Textarea id={`text-${id}`} value={text} onChange={(e) => setText(e.target.value)} disabled={busy} />
        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={() => save.mutate()}
            disabled={busy || !text.trim() || text === initialText}
          >
            Save text
          </Button>
          <Button variant="destructive" onClick={() => remove.mutate()} disabled={busy}>
            Delete capture
          </Button>
        </div>
      </div>

      <fieldset className="space-y-2" disabled={busy}>
        <legend className="text-sm font-medium">Turn into</legend>
        {targets.map((target) => (
          <div key={target.key} className="flex flex-col gap-2 rounded-lg border p-2 sm:flex-row">
            <Select
              aria-label="Type"
              value={target.type}
              onChange={(e) => update(target.key, { type: e.target.value as TargetType })}
              className="sm:w-28"
            >
              <option value="note">Note</option>
              <option value="task">Task</option>
            </Select>
            <Input
              aria-label="Title"
              value={target.title}
              onChange={(e) => update(target.key, { title: e.target.value })}
              placeholder="Title"
            />
            <Button
              variant="ghost"
              onClick={() => setTargets((all) => all.filter((t) => t.key !== target.key))}
              aria-label="Remove this item"
            >
              Remove
            </Button>
          </div>
        ))}
        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={() => {
              setTargets((all) => [...all, { key: next, type: "task", title: "", body: "" }]);
              setNext(next + 1);
            }}
          >
            Add another item
          </Button>
          <Button onClick={() => promote.mutate()} disabled={!canPromote}>
            {promote.isPending ? "Promoting…" : "Promote"}
          </Button>
        </div>
      </fieldset>

      {error && (
        <p role="alert" className="text-sm text-destructive">
          Failed: {error}. Your capture is kept; you can retry.
        </p>
      )}
      <Button variant="ghost" onClick={onClose}>
        Close
      </Button>
    </div>
  );
}
