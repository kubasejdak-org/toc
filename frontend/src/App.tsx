import { NavLink, Route, Routes } from "react-router-dom";
import { cn } from "@/lib/utils";
import { FocusPage } from "@/pages/FocusPage";
import { InboxPage } from "@/pages/InboxPage";
import { ScratchpadPage } from "@/pages/ScratchpadPage";
import { StatusPage } from "@/pages/StatusPage";
import { TasksPage } from "@/pages/TasksPage";

const LINKS = [
  { to: "/", label: "Inbox" },
  { to: "/tasks", label: "Tasks" },
  { to: "/focus", label: "Focus" },
  { to: "/scratchpad", label: "Scratchpad" },
  { to: "/status", label: "Status" },
];

export default function App() {
  return (
    <div className="flex min-h-screen flex-col-reverse bg-background text-foreground md:flex-col">
      <main className="flex-1">
        <Routes>
          <Route path="/" element={<InboxPage />} />
          <Route path="/tasks" element={<TasksPage />} />
          <Route path="/focus" element={<FocusPage />} />
          <Route path="/scratchpad" element={<ScratchpadPage />} />
          <Route path="/status" element={<StatusPage />} />
        </Routes>
      </main>
      {/* Bottom bar on phones, top bar from tablet width up. */}
      <nav
        aria-label="Main"
        className="sticky bottom-0 z-10 border-t bg-background md:static md:order-first md:border-t-0 md:border-b"
      >
        <ul className="mx-auto flex max-w-2xl">
          {LINKS.map(({ to, label }) => (
            <li key={to} className="flex-1 md:flex-none">
              <NavLink
                to={to}
                end
                className={({ isActive }) =>
                  cn(
                    "block px-4 py-3 text-center text-sm",
                    isActive
                      ? "border-t-2 border-primary font-semibold md:border-t-0 md:border-b-2"
                      : "text-muted-foreground",
                  )
                }
              >
                {label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  );
}
