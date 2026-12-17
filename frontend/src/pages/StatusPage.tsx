import { useQuery } from "@tanstack/react-query";
import { fetchHealth } from "@/api/health";
import { PageHeader } from "@/components/PageHeader";
import { VersionButton } from "@/components/VersionButton";

export function StatusPage() {
  const { data, error, isPending } = useQuery({ queryKey: ["health"], queryFn: fetchHealth });

  let text = "Backend OK";
  if (isPending) text = "Checking backend…";
  else if (error || data?.status !== "ok") text = "Backend unavailable";

  return (
    <>
      <PageHeader title="TOC" subtitle="Connection to the backend." />
      <p role="status" data-testid="backend-status" className="rounded-xl border bg-card p-4 text-sm shadow-xs">
        {text}
      </p>
      {data?.version && (
        <p className="mt-3 text-sm text-muted-foreground">
          Version <VersionButton version={data.version} />
        </p>
      )}
    </>
  );
}
