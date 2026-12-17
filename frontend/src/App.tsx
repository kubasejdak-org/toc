import { Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/AppShell";
import { FocusPage } from "@/pages/FocusPage";
import { InboxPage } from "@/pages/InboxPage";
import { ScratchpadPage } from "@/pages/ScratchpadPage";
import { StatusPage } from "@/pages/StatusPage";
import { TasksPage } from "@/pages/TasksPage";

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<InboxPage />} />
        <Route path="/tasks" element={<TasksPage />} />
        <Route path="/focus" element={<FocusPage />} />
        <Route path="/scratchpad" element={<ScratchpadPage />} />
        <Route path="/status" element={<StatusPage />} />
      </Routes>
    </AppShell>
  );
}
