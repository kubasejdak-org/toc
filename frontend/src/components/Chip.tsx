import type { ReactNode } from "react";
import { Check } from "lucide-react";
import { cn } from "@/lib/utils";

/** A toggle button for filters. Its pressed state is shown with a check mark, not only with colour. */
export function Chip({ pressed, onClick, children }: { pressed: boolean; onClick: () => void; children: ReactNode }) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={onClick}
      className={cn(
        "inline-flex h-8 items-center gap-1.5 rounded-lg border px-3 text-sm font-medium transition-colors focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none",
        pressed
          ? "border-primary/40 bg-primary/10 text-primary"
          : "bg-background text-muted-foreground hover:bg-muted hover:text-foreground",
      )}
    >
      {pressed && <Check className="size-3.5" />}
      {children}
    </button>
  );
}
