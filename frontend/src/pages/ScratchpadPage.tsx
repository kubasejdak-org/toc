import { useQuery } from "@tanstack/react-query";
import { getScratchpad } from "@/api/scratchpad";
import { ScratchpadEditor } from "@/components/ScratchpadEditor";

export function ScratchpadPage() {
  // The server copy is fetched once; after that the editor owns the text.
  const query = useQuery({ queryKey: ["scratchpad"], queryFn: getScratchpad, staleTime: Infinity, gcTime: 0 });
  return (
    <section className="mx-auto max-w-2xl space-y-4 p-4">
      <h1 className="text-2xl font-semibold">Scratchpad</h1>
      {query.isPending && <p className="text-sm text-muted-foreground">Loading…</p>}
      {query.error && (
        <p role="alert" className="text-sm text-destructive">
          Could not load the Scratchpad: {query.error.message}
        </p>
      )}
      {query.data && <ScratchpadEditor initial={query.data} />}
    </section>
  );
}
