import { useQuery } from "@tanstack/react-query";
import { getScratchpad } from "@/api/scratchpad";
import { ErrorNote } from "@/components/ListCard";
import { PageHeader } from "@/components/PageHeader";
import { ScratchpadEditor } from "@/components/ScratchpadEditor";

export function ScratchpadPage() {
  // The server copy is fetched once; after that the editor owns the text.
  const query = useQuery({ queryKey: ["scratchpad"], queryFn: getScratchpad, staleTime: Infinity, gcTime: 0 });
  return (
    <>
      <PageHeader title="Scratchpad" subtitle="One page for anything unstructured. It saves as you type." />
      {query.isPending && <p className="text-sm text-muted-foreground">Loading…</p>}
      {query.error && <ErrorNote>Could not load the Scratchpad: {query.error.message}</ErrorNote>}
      {query.data && <ScratchpadEditor initial={query.data} />}
    </>
  );
}
