import type { ReactNode } from "react";

/** Rounded container whose children are rows separated by hairlines. */
export function ListCard({ children }: { children: ReactNode }) {
  return <ul className="divide-y overflow-hidden rounded-xl border bg-card shadow-xs">{children}</ul>;
}

export function EmptyState({ children }: { children: ReactNode }) {
  return <p className="rounded-xl border border-dashed p-8 text-center text-sm text-muted-foreground">{children}</p>;
}

export function ErrorNote({ children }: { children: ReactNode }) {
  return (
    <p role="alert" className="rounded-lg border border-destructive/30 bg-destructive/10 p-3 text-sm text-destructive">
      {children}
    </p>
  );
}
