import { Route, Routes } from "react-router-dom";
import { StatusPage } from "@/pages/StatusPage";

export default function App() {
  return (
    <main className="min-h-screen bg-background text-foreground">
      <Routes>
        <Route path="/" element={<StatusPage />} />
      </Routes>
    </main>
  );
}
