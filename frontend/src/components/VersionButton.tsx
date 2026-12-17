import { useState } from "react";
import { ChangelogDialog } from "@/components/ChangelogDialog";
import { versionLabel } from "@/lib/changelog";
import { cn } from "@/lib/utils";

/** The version label; clicking it opens the changelog. */
export function VersionButton({ version, className }: { version: string; className?: string }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button"
        className={cn(
          "rounded-sm underline decoration-dotted underline-offset-4 outline-none hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring/50",
          className,
        )}
        title="Show what's new in this version"
        aria-label={`Version ${versionLabel(version)}, show what's new`}
        onClick={() => setOpen(true)}
      >
        {versionLabel(version)}
      </button>
      <ChangelogDialog open={open} onOpenChange={setOpen} />
    </>
  );
}
