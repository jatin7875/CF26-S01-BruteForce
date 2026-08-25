"use client";
import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Activity, Bell, GitBranch, History, LayoutDashboard, Radio, Server, Siren } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";
import { useRealtime } from "../realtime/RealtimeProvider";
import { cityApi } from "../services/api";
import { CitizenReportForm } from "./CitizenReportForm";

const nav = [
  { group: "OPERATIONS", items: [["/overview", "Overview", LayoutDashboard], ["/events", "Live Events", Radio], ["/incidents", "Incident Center", Siren], ["/replay", "Replay Studio", History]] },
  { group: "ANALYSIS", items: [["/provenance", "Provenance", GitBranch], ["/services", "Service Health", Server], ["/load-testing", "Load Testing", Activity]] }
] as const;

export function AppShell() {
  const [now, setNow] = useState(new Date());
  const [open, setOpen] = useState(false);
  const { status: socketStatus } = useRealtime();
  const { data: health } = useQuery({ queryKey: ["health"], queryFn: cityApi.getHealth, refetchInterval: 30_000, retry: 1 });
  
  const operational = socketStatus === "CONNECTED" && health?.status === "healthy";
  const stateLabel = operational ? "SYSTEM OPERATIONAL" : socketStatus === "RECONNECTING" ? "RECONNECTING" : "SYSTEM DEGRADED";
  
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);
  
  return (
    <main className="ops-shell">
      <aside className={`sidebar ${open ? 'open' : ''}`}>
        <div className="brand-mark">CP</div>
        <div className="brand-copy"><strong>CityPulse</strong><span>EVENT FABRIC</span></div>
        <nav>
          {nav.map(g => (
            <div key={g.group}>
              <p>{g.group}</p>
              {g.items.map(([to, label, Icon]) => (
                <NavLink key={label as string} to={to as string} className={({ isActive }) => isActive ? 'active' : ''} onClick={() => setOpen(false)}>
                  <Icon size={18} /><span>{label as string}</span>
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className={`sidebar-status socket-${socketStatus.toLowerCase()}`}>
          <i />{socketStatus === "CONNECTED" ? "Event fabric connected" : socketStatus.toLowerCase()}
        </div>
      </aside>
      
      <section className="workspace">
        <header className="topbar">
          <button className="mobile-nav" onClick={() => setOpen(x => !x)}>CP</button>
          
          <div className="center-name">
            <strong>CityPulse</strong>
            <span>City Operations Center</span>
          </div>
          
          <div className="system-readout">
            <span className="location">Nagpur City</span>
            <span className="divider">|</span>
            <b className="fabric-live">EVENT FABRIC <span className="live-dot-key">●</span> LIVE</b>
            <span className="divider">|</span>
            <span className={operational ? "healthy" : "degraded"}><i />{stateLabel}</span>
            <span className="divider">|</span>
            <time>{now.toLocaleTimeString('en-IN', { hour12: false })}</time>
          </div>
        </header>
        
        <div className="content"><Outlet /></div>
        
        <footer>
          <span>Environment: <b>Simulation</b></span>
          <span>Event fabric: <b>{socketStatus}</b></span>
          <span>Kafka: <b>{health?.kafka ?? "checking"}</b></span>
          <span>Redis: <b>{health?.redis ?? "checking"}</b></span>
          <span>WebSocket clients: <b>{health?.websocketClients ?? "—"}</b></span>
        </footer>
      </section>
      <CitizenReportForm />
    </main>
  );
}
