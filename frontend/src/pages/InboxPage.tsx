import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ChevronDown, FileText, Plus, SquareCheck, Zap, type LucideIcon } from "lucide-react";
import { useState, type FormEvent } from "react";
import { createCapture, createNote, createTask, listInbox, type InboxItem } from "@/api/inbox";
import { CapturePanel } from "@/components/CapturePanel";
import { ItemPanel } from "@/components/ItemPanel";
import { ListSkeleton } from "@/components/ListSkeleton";
import { QueryError } from "@/components/QueryError";
import { EmptyState, ErrorNote, ListCard } from "@/components/ListCard";
import { PageHeader, SectionTitle } from "@/components/PageHeader";
import { Badge, type BadgeVariant } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Select, Textarea } from "@/components/ui/field";
import { cn } from "@/lib/utils";

const TYPES: Record<InboxItem["type"], { label: string; icon: LucideIcon; variant: BadgeVariant }> = {
  capture: { label: "Capture", icon: Zap, variant: "warning" },
  note: { label: "Note", icon: FileText, variant: "info" },
  task: { label: "Task", icon: SquareCheck, variant: "success" },
};

function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short" });
}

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
    <>
      <PageHeader
        title="Inbox"
        subtitle="Capture first, decide later."
        aside={inbox.data && `${inbox.data.length} ${inbox.data.length === 1 ? "item" : "items"}`}
      />

      <div className="mb-8 grid gap-4 lg:grid-cols-2">
        <form onSubmit={submitCapture} className="space-y-3 rounded-xl border bg-card p-4 shadow-xs">
          <label htmlFor="capture-text" className="flex items-center gap-2 text-sm font-semibold">
            <Zap className="size-4 text-status-warning" />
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
            <ErrorNote>Not saved: {capture.error.message}. Your text is still here; try again.</ErrorNote>
          )}
        </form>

        <form onSubmit={submitQuick} className="space-y-3 rounded-xl border bg-card p-4 shadow-xs">
          <label htmlFor="quick-title" className="flex items-center gap-2 text-sm font-semibold">
            <Plus className="size-4 text-primary" />
            Quick add
          </label>
          <div className="flex flex-col gap-2 sm:flex-row lg:flex-col xl:flex-row">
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
          </div>
          <Button type="submit" disabled={quick.isPending || !title.trim()}>
            Add to Inbox
          </Button>
          {quick.error && <ErrorNote>Not saved: {quick.error.message}. Your title is still here; try again.</ErrorNote>}
        </form>
      </div>

      <section>
        <SectionTitle title="Awaiting review" count={inbox.data?.length} />
        {inbox.isPending && <ListSkeleton />}
        {inbox.error && (
          <QueryError title="Could not load the Inbox" error={inbox.error} onRetry={() => void inbox.refetch()} />
        )}
        {inbox.data?.length === 0 && <EmptyState>Nothing to review.</EmptyState>}
        {inbox.data && inbox.data.length > 0 && (
          <ListCard>
            {inbox.data.map((item) => (
              <InboxRow
                key={item.id}
                item={item}
                open={open === item.id}
                onToggle={() => setOpen(open === item.id ? null : item.id)}
              />
            ))}
          </ListCard>
        )}
      </section>
    </>
  );
}

function InboxRow({ item, open, onToggle }: { item: InboxItem; open: boolean; onToggle: () => void }) {
  const { label, icon: Icon, variant } = TYPES[item.type];
  return (
    <li>
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        className="flex w-full items-center gap-3 px-4 py-3 text-left transition-colors hover:bg-muted/40"
      >
        <Badge variant={variant} className="w-24 shrink-0 justify-center">
          <Icon />
          {label}
        </Badge>
        <span className="min-w-0 flex-1 truncate font-medium">{item.title || "(empty)"}</span>
        <span className="hidden text-xs text-muted-foreground sm:block">{formatDate(item.updated_at)}</span>
        <ChevronDown
          className={cn("size-4 shrink-0 text-muted-foreground transition-transform", open && "rotate-180")}
        />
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
