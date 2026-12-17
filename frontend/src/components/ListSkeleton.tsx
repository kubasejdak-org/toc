import { Skeleton } from "@/components/ui/skeleton";

/** Placeholder rows while a list loads. Announced as "Loading" to assistive technology. */
export function ListSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div role="status" aria-label="Loading" className="grid gap-2">
      {Array.from({ length: rows }, (_, index) => (
        <Skeleton key={index} className="h-12 rounded-xl" />
      ))}
    </div>
  );
}
