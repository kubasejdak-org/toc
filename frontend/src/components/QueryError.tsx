import { Button } from "@/components/ui/button";
import { ErrorNote } from "@/components/ListCard";

/** A failed load, with the reason and a retry. Content already on screen stays; this is shown in its place. */
export function QueryError({ title, error, onRetry }: { title: string; error: Error; onRetry: () => void }) {
  return (
    <div className="grid justify-items-start gap-3">
      <ErrorNote>
        {title}: {error.message}
      </ErrorNote>
      <Button variant="outline" onClick={onRetry}>
        Try again
      </Button>
    </div>
  );
}
