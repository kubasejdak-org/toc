import { useQuery } from "@tanstack/react-query";
import { fetchHealth } from "@/api/health";

export function StatusPage() {
  const { data, error, isPending } = useQuery({ queryKey: ["health"], queryFn: fetchHealth });

  let text = "Backend OK";
  if (isPending) text = "Checking backend…";
  else if (error || data?.status !== "ok") text = "Backend unavailable";

  return (
    <section className="p-6">
      <h1 className="text-2xl font-semibold">TOC</h1>
      <p role="status" data-testid="backend-status" className="mt-2 text-muted-foreground">
        {text}
      </p>
    </section>
  );
}
