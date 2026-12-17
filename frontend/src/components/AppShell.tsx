import { useQuery } from "@tanstack/react-query";
import { CircleCheck, CircleAlert, Crosshair, Inbox, ListChecks, NotebookPen, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { fetchHealth } from "@/api/health";
import { ThemeMenu } from "@/components/ThemeMenu";
import { VersionButton } from "@/components/VersionButton";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

const LINKS: { to: string; label: string; icon: LucideIcon }[] = [
  { to: "/", label: "Inbox", icon: Inbox },
  { to: "/tasks", label: "Tasks", icon: ListChecks },
  { to: "/focus", label: "Focus", icon: Crosshair },
  { to: "/scratchpad", label: "Scratchpad", icon: NotebookPen },
];

function Brand() {
  return (
    <div className="flex items-center gap-2.5">
      <span className="grid size-8 place-items-center rounded-lg bg-primary text-sm font-bold text-primary-foreground">
        T
      </span>
      <span className="text-base font-semibold tracking-tight">TOC</span>
    </div>
  );
}

/** The health badge links to the Status page; on phones (`compact`) it is the only entry to it. */
function SystemStatus({ compact = false }: { compact?: boolean }) {
  const health = useQuery({ queryKey: ["health"], queryFn: fetchHealth, refetchInterval: 30_000 });
  const ok = health.data?.status === "ok";
  return (
    <div className="space-y-2">
      <NavLink to="/status" aria-label="System status">
        <Badge
          variant={health.isPending ? "neutral" : ok ? "success" : "danger"}
          className={compact ? undefined : "w-full justify-center py-1.5"}
        >
          {ok ? <CircleCheck /> : <CircleAlert />}
          {health.isPending ? "Checking…" : ok ? "System OK" : "Backend unavailable"}
        </Badge>
      </NavLink>
      {!compact && health.data?.version && (
        <p className="text-center text-xs text-muted-foreground">
          <VersionButton version={health.data.version} />
        </p>
      )}
    </div>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen bg-background text-foreground md:grid md:grid-cols-[15rem_minmax(0,1fr)]">
      <aside className="sticky top-0 hidden h-screen flex-col border-r bg-sidebar text-sidebar-foreground md:flex">
        <div className="flex h-14 items-center border-b px-4">
          <Brand />
        </div>
        <nav aria-label="Main" className="flex-1 space-y-1 p-3">
          {LINKS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-sidebar-accent text-sidebar-accent-foreground"
                    : "text-muted-foreground hover:bg-sidebar-accent/60 hover:text-foreground",
                )
              }
            >
              <Icon className="size-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="space-y-2 border-t p-3">
          <SystemStatus />
          <div className="flex items-center justify-between px-1 text-xs text-muted-foreground">
            <span>Personal workspace</span>
            <ThemeMenu />
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-col pb-20 md:pb-0">
        <header className="sticky top-0 z-10 flex h-14 items-center justify-between border-b bg-background/90 px-4 backdrop-blur md:hidden">
          <Brand />
          <div className="flex items-center gap-1">
            <SystemStatus compact />
            <ThemeMenu />
          </div>
        </header>
        <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-6 md:px-8 md:py-8">{children}</main>
      </div>

      <nav aria-label="Main" className="fixed inset-x-0 bottom-0 z-10 border-t bg-background md:hidden">
        <ul className="flex">
          {LINKS.map(({ to, label, icon: Icon }) => (
            <li key={to} className="flex-1">
              <NavLink
                to={to}
                end
                className={({ isActive }) =>
                  cn(
                    "flex flex-col items-center gap-0.5 py-2 text-[11px] font-medium",
                    isActive ? "text-primary" : "text-muted-foreground",
                  )
                }
              >
                <Icon className="size-5" />
                {label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  );
}
