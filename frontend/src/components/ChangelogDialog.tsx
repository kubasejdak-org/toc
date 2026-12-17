import { Fragment, type ReactNode } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorNote } from "@/components/ListCard";
import { runningRelease, useChangelog, versionLabel } from "@/lib/changelog";

/** Entries may contain `code` spans; everything else is plain text, never HTML. */
function inline(text: string): ReactNode {
  return text.split(/`([^`]+)`/).map((part, index) =>
    index % 2 === 1 ? (
      <code key={index} className="rounded bg-muted px-1 py-0.5 font-mono text-xs">
        {part}
      </code>
    ) : (
      <Fragment key={index}>{part}</Fragment>
    ),
  );
}

/** "What's new": the project's CHANGELOG.md, with the section of the running version marked. */
export function ChangelogDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const changelog = useChangelog(open);
  const running = changelog.data ? runningRelease(changelog.data) : undefined;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[85svh] grid-rows-[auto_minmax(0,1fr)] sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>What's new</DialogTitle>
          <DialogDescription>
            {changelog.data ? (
              <>
                You are running <span className="font-mono">{versionLabel(changelog.data.current)}</span>.
              </>
            ) : (
              "Changes in TOC, newest first."
            )}
          </DialogDescription>
        </DialogHeader>
        <div className="-mx-1 min-h-0 overflow-y-auto px-1">
          {changelog.isPending ? (
            <Skeleton className="h-48 rounded-lg" />
          ) : changelog.isError ? (
            <div className="grid gap-3">
              <ErrorNote>The changelog could not be loaded: {changelog.error.message}</ErrorNote>
              <Button variant="outline" className="justify-self-start" onClick={() => void changelog.refetch()}>
                Try again
              </Button>
            </div>
          ) : changelog.data.releases.length === 0 ? (
            <p className="py-8 text-center text-sm text-muted-foreground">No changelog is available for this build.</p>
          ) : (
            <ol className="grid gap-6">
              {changelog.data.releases.map((release) => (
                <li key={release.version}>
                  <h3 className="flex flex-wrap items-center gap-2 text-sm font-semibold">
                    {release.unreleased ? "Unreleased" : versionLabel(release.version)}
                    {release.date && <span className="font-normal text-muted-foreground">{release.date}</span>}
                    {release === running && <Badge variant="info">Your version</Badge>}
                  </h3>
                  {release.unreleased && (
                    <p className="mt-0.5 text-xs text-muted-foreground">Changes since the latest release.</p>
                  )}
                  {release.groups.map((group) => (
                    <section key={group.title} className="mt-3">
                      <h4 className="text-xs font-medium tracking-wide text-muted-foreground uppercase">
                        {group.title}
                      </h4>
                      <ul className="mt-1.5 grid list-disc gap-1.5 pl-5 text-sm marker:text-muted-foreground">
                        {group.items.map((item) => (
                          <li key={item}>{inline(item)}</li>
                        ))}
                      </ul>
                    </section>
                  ))}
                </li>
              ))}
            </ol>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
