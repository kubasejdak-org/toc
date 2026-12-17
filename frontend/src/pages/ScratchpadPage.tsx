import { useQuery } from "@tanstack/react-query";
import { getScratchpad } from "@/api/scratchpad";
import { ListSkeleton } from "@/components/ListSkeleton";
import { QueryError } from "@/components/QueryError";
import { PageHeader } from "@/components/PageHeader";
import { ScratchpadEditor } from "@/components/ScratchpadEditor";

export function ScratchpadPage() {
  // The server copy is fetched once; after that the editor owns the text.
  const query = useQuery({ queryKey: ["scratchpad"], queryFn: getScratchpad, staleTime: Infinity, gcTime: 0 });
  return (
    <>
      <PageHeader title="Scratchpad" subtitle="One page for anything unstructured. It saves as you type." />
      {query.isPending && <ListSkeleton rows={1} />}
      {query.error && (
        <QueryError title="Could not load the Scratchpad" error={query.error} onRetry={() => void query.refetch()} />
      )}
      {query.data && <ScratchpadEditor initial={query.data} />}
    </>
  );
}
