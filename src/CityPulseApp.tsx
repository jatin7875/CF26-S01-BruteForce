"use client";
import { useEffect, useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { IncidentDetailPage } from "./pages/IncidentDetailPage";
import { IncidentsPage } from "./pages/IncidentsPage";
import { LiveEventsPage } from "./pages/LiveEventsPage";
import { LoadTestingPage } from "./pages/LoadTestingPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ProvenancePage } from "./pages/ProvenancePage";
import { ReplayPage } from "./pages/ReplayPage";
import { ServicesPage } from "./pages/ServicesPage";
import { RealtimeProvider } from "./realtime/RealtimeProvider";

const client = new QueryClient({ defaultOptions: { queries: { staleTime: 30_000, retry: 1 } } });

function AppRoutes() {
  return (
    <RealtimeProvider>
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<Navigate to="/overview" replace />} />
          <Route path="/overview" element={<OverviewPage />} />
          <Route path="/events" element={<LiveEventsPage />} />
          <Route path="/incidents" element={<IncidentsPage />} />
          <Route path="/incidents/:incidentId" element={<IncidentDetailPage />} />
          <Route path="/replay" element={<ReplayPage />} />
          <Route path="/provenance" element={<ProvenancePage />} />
          <Route path="/services" element={<ServicesPage />} />
          <Route path="/load-testing" element={<LoadTestingPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </RealtimeProvider>
  );
}

export function CityPulseApp() {
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    const id = setTimeout(() => setMounted(true), 0);
    return () => clearTimeout(id);
  }, []);
  if (!mounted) return <div className="app-boot"><b>CityPulse</b><span>Preparing operational view…</span></div>;
  return (
    <QueryClientProvider client={client}>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
