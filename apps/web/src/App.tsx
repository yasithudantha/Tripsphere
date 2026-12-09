import { Routes, Route } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { SystemStatusPage } from "./pages/SystemStatusPage";

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<SystemStatusPage />} />
      </Routes>
    </AppShell>
  );
}