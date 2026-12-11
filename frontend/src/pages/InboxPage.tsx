import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { createCapture, createNote, createTask, listInbox, type InboxItem } from "@/api/inbox";
import { CapturePanel } from "@/components/CapturePanel";
import { ItemPanel } from "@/components/ItemPanel";
import { Button } from "@/components/ui/button";
import { Input, Select, Textarea } from "@/components/ui/field";

const LABELS = { capture: "Capture", note: "Note", task: "Task" } as const;

export function InboxPage() {
  const client = useQueryClient();
  const inbox = useQuery({ queryKey: ["inbox"], queryFn: listInbox });
  const [open, setOpen] = useState<string | null>(null);
  const refresh = () => client.invalidateQueries({ queryKey: ["inbox"] });

  const [text, setText] = useState("");
  const capture = useMutation({
    mutationFn: () => createCapture(text),
    onSuccess: () => {
      setText("");
      void refresh();
    },
  });

  const [kind, setKind] = useState<"note" | "task">("task");
  const [title, setTitle] = useState("");
  const quick = useMutation({
    mutationFn: (): Promise<unknown> => (kind === "note" ? createNote(title) : createTask(title)),
    onSuccess: () => {
      setTitle("");
      void refresh();
    },
  });

  const submitCapture = (event: FormEvent) => {
    event.preventDefault();
    if (text.trim()) capture.mutate();
  };
  const submitQuick = (event: FormEvent) => {
    event.preventDefault();
    if (title.trim()) quick.mutate();
  };

  return (
    <section className="mx-auto max-w-2xl space-y-6 p-4">
      <h1 className="text-2xl font-semibold">Inbox</h1>

      <form onSubmit={submitCapture} className="space-y-2">
        <label htmlFor="capture-text" className="text-sm font-medium">
          Capture a thought
        </label>
        <Textarea
          id="capture-text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Text or a link, no need to decide what it is yet"
        />
        <Button type="submit" disabled={capture.isPending || !text.trim()}>
          {capture.isPending ? "Saving…" : "Capture"}
        </Button>
        {capture.error && (
          <p role="alert" className="text-sm text-destructive">
            Not saved: {capture.error.message}. Your text is still here; try again.
          </p>
        )}
      </form>

      <form onSubmit={submitQuick} className="space-y-2">
        <label htmlFor="quick-title" className="text-sm font-medium">
          Quick add
        </label>
        <div className="flex flex-col gap-2 sm:flex-row">
          <Select
            aria-label="Type"
            value={kind}
            onChange={(e) => setKind(e.target.value as "note" | "task")}
            className="sm:w-28"
          >
            <option value="task">Task</option>
            <option value="note">Note</option>
          </Select>
          <Input id="quick-title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Title" />
          <Button type="submit" disabled={quick.isPending || !title.trim()}>
            Add to Inbox
          </Button>
        </div>
        {quick.error && (
          <p role="alert" className="text-sm text-destructive">
            Not saved: {quick.error.message}. Your title is still here; try again.
          </p>
        )}
      </form>

      <div>
        <h2 className="mb-2 text-lg font-medium">Awaiting review</h2>
        {inbox.isPending && <p className="text-sm text-muted-foreground">Loading…</p>}
        {inbox.error && (
          <p role="alert" className="text-sm text-destructive">
            Could not load the Inbox: {inbox.error.message}
          </p>
        )}
        {inbox.data?.length === 0 && <p className="text-sm text-muted-foreground">Nothing to review.</p>}
        <ul className="space-y-2">
          {inbox.data?.map((item) => (
            <InboxRow
              key={item.id}
              item={item}
              open={open === item.id}
              onToggle={() => setOpen(open === item.id ? null : item.id)}
            />
          ))}
        </ul>
      </div>
    </section>
  );
}

function InboxRow({ item, open, onToggle }: { item: InboxItem; open: boolean; onToggle: () => void }) {
  return (
    <li className="rounded-lg border">
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        className="flex w-full items-center gap-3 p-3 text-left"
      >
        <span className="rounded border px-1.5 py-0.5 text-xs font-medium">{LABELS[item.type]}</span>
        <span className="truncate">{item.title || "(empty)"}</span>
      </button>
      {open &&
        (item.type === "capture" ? (
          <CapturePanel id={item.id} onClose={onToggle} />
        ) : (
          <ItemPanel type={item.type} id={item.id} onClose={onToggle} />
        ))}
    </li>
  );
}
