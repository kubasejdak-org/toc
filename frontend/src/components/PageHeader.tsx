import type { ReactNode } from "react";

export function PageHeader({ title, subtitle, aside }: { title: string; subtitle: string; aside?: ReactNode }) {
  return (
    <header className="mb-6 flex items-end justify-between gap-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        <p className="mt-1 text-sm text-muted-foreground">{subtitle}</p>
      </div>
      {aside && <div className="text-sm text-muted-foreground">{aside}</div>}
    </header>
  );
}

/** Section title with a count pill, like "Overdue 3". */
export function SectionTitle({ title, count }: { title: string; count?: number }) {
  return (
    <h2 className="mb-2 flex items-center gap-2 text-sm font-semibold">
      {title}
      {count !== undefined && (
        <span className="rounded-full bg-muted px-2 py-0.5 text-xs font-medium text-muted-foreground">{count}</span>
      )}
    </h2>
  );
}
