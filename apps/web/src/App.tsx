import { Routes, Route } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { SystemStatusPage } from "./pages/SystemStatusPage";
import { AuthPage } from "./pages/AuthPage";
import { ProfilePage } from "./pages/ProfilePage";
import { TripsPage } from "./pages/TripsPage";
import { TripDetailPage } from "./pages/TripDetailPage";
import { ExploreComparePage } from "./pages/ExploreComparePage";
import { AlertsPage } from "./pages/AlertsPage";

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<SystemStatusPage />} />
        <Route path="/login" element={<AuthPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/trips" element={<TripsPage />} />
        <Route path="/trips/:tripId" element={<TripDetailPage />} />
        <Route path="/explore" element={<ExploreComparePage />} />
        <Route path="/alerts" element={<AlertsPage />} />
      </Routes>
    </AppShell>
  );
}