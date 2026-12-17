import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "@/api/client";
import { saveScratchpad, getScratchpad, type Scratchpad } from "@/api/scratchpad";
import { CircleAlert, CircleCheck, Circle, LoaderCircle, TriangleAlert, type LucideIcon } from "lucide-react";
import { Badge, type BadgeVariant } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/field";

export const AUTOSAVE_DELAY_MS = 800;
export const RETRY_DELAY_MS = 5000;
const DRAFT_KEY = "toc.scratchpad.draft";

type State = "saved" | "dirty" | "saving" | "failed" | "conflict";

const MESSAGES: Record<State, string> = {
  saved: "Saved",
  dirty: "Unsaved changes",
  saving: "Saving…",
  failed: "Not saved, retrying. Your text is kept in this browser.",
  conflict: "Changed elsewhere. Nothing was overwritten.",
};

const BADGES: Record<State, { variant: BadgeVariant; icon: LucideIcon }> = {
  saved: { variant: "success", icon: CircleCheck },
  dirty: { variant: "neutral", icon: Circle },
  saving: { variant: "info", icon: LoaderCircle },
  failed: { variant: "danger", icon: CircleAlert },
  conflict: { variant: "warning", icon: TriangleAlert },
};

/** Autosaving text area. The text on screen is the draft; it is also mirrored to local storage until saved. */
export function ScratchpadEditor({ initial }: { initial: Scratchpad }) {
  const stored = localStorage.getItem(DRAFT_KEY);
  const [text, setText] = useState(stored !== null && stored !== initial.body ? stored : initial.body);
  const [state, setState] = useState<State>(stored !== null && stored !== initial.body ? "dirty" : "saved");
  const [message, setMessage] = useState<string | null>(null);
  const revision = useRef(initial.revision);
  const latest = useRef(text);
  const saving = useRef(false);
  const conflict = useRef(false);
  const timer = useRef<number | undefined>(undefined);

  const save = useCallback(async () => {
    if (saving.current || conflict.current) return;
    saving.current = true;
    const sent = latest.current;
    setState("saving");
    try {
      const result = await saveScratchpad(sent, revision.current);
      revision.current = result.revision;
      saving.current = false;
      if (latest.current === sent) {
        localStorage.removeItem(DRAFT_KEY);
        setState("saved");
      } else {
        void save(); // Typed while saving.
      }
    } catch (error) {
      saving.current = false;
      if (error instanceof ApiError && error.status === 412) {
        conflict.current = true;
        if (error.currentRevision) revision.current = error.currentRevision;
        setState("conflict");
      } else {
        setState("failed");
        timer.current = window.setTimeout(() => void save(), RETRY_DELAY_MS);
      }
    }
  }, []);

  const schedule = useCallback(
    (delay: number) => {
      window.clearTimeout(timer.current);
      timer.current = window.setTimeout(() => void save(), delay);
    },
    [save],
  );

  useEffect(() => {
    if (state === "dirty" && !saving.current) schedule(AUTOSAVE_DELAY_MS);
    const online = () => {
      if (!conflict.current && latest.current !== initial.body) schedule(0);
    };
    window.addEventListener("online", online);
    return () => {
      window.removeEventListener("online", online);
      window.clearTimeout(timer.current);
    };
  }, []);

  const onChange = (value: string) => {
    setText(value);
    latest.current = value;
    localStorage.setItem(DRAFT_KEY, value);
    if (conflict.current) return;
    setState(saving.current ? "saving" : "dirty");
    schedule(AUTOSAVE_DELAY_MS);
  };

  const resolve = async (keepMine: boolean) => {
    setMessage(null);
    try {
      if (keepMine) {
        const current = await getScratchpad();
        revision.current = current.revision;
      } else {
        const current = await getScratchpad();
        revision.current = current.revision;
        setText(current.body);
        latest.current = current.body;
        localStorage.removeItem(DRAFT_KEY);
        conflict.current = false;
        setState("saved");
        return;
      }
      conflict.current = false;
      void save();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Failed");
    }
  };

  const { variant, icon: Icon } = BADGES[state];
  return (
    <div className="overflow-hidden rounded-xl border bg-card shadow-xs">
      <div className="flex items-center justify-between border-b bg-muted/30 px-4 py-2">
        <span className="text-sm font-medium">Notes to self</span>
        <p role="status" data-testid="save-state">
          <Badge variant={variant}>
            <Icon className={state === "saving" ? "animate-spin" : undefined} />
            {MESSAGES[state]}
          </Badge>
        </p>
      </div>
      <Textarea
        aria-label="Scratchpad"
        value={text}
        onChange={(e) => onChange(e.target.value)}
        className="min-h-[55vh] rounded-none border-0 bg-transparent p-4 focus-visible:ring-0"
        placeholder="Write anything…"
      />
      {state === "conflict" && (
        <div className="flex flex-wrap gap-2 border-t bg-muted/30 p-3">
          <Button onClick={() => void resolve(true)}>Keep my version</Button>
          <Button variant="outline" onClick={() => void resolve(false)}>
            Load the other version (discards mine)
          </Button>
        </div>
      )}
      {message && (
        <p role="alert" className="border-t p-3 text-sm text-destructive">
          {message}
        </p>
      )}
    </div>
  );
}
