"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { EmptyState, LoadingRows, PageHeader, SeverityBadge, StatusBadge } from "../components/Common";
import { cityApi } from "../services/api";

export function IncidentsPage() {
  const { data = [], isLoading, isError, refetch } = useQuery({ queryKey: ["incidents"], queryFn: cityApi.getIncidents, refetchInterval: 10_000 });
  const [tab, setTab] = useState("Active");
  const [selected, setSelected] = useState(0);
  const navigate = useNavigate();
  const rows = data.filter((item) => tab === "All" || (tab === "Active" && item.status === "ACTIVE") || (tab === "Critical" && item.severityLevel === "CRITICAL") || item.status === tab.toUpperCase());
  const item = rows[selected] ?? rows[0];

  return <>
    <PageHeader eyebrow="INCIDENT INTELLIGENCE" title="Incident Command Center" subtitle="Correlated city incidents persisted in PostgreSQL"/>
    <div className="tabs">{["Active", "Critical", "Monitoring", "Resolved", "All"].map((name) => <button className={tab === name ? "active" : ""} onClick={() => { setTab(name); setSelected(0); }} key={name}>{name}</button>)}</div>
    {isLoading ? <LoadingRows/> : isError ? <EmptyState><b>Unable to load incidents from CityPulse API.</b><button className="secondary-button" onClick={() => refetch()}>Retry</button></EmptyState> : !rows.length ? <EmptyState><b>No incidents in this view.</b><span>Choose another incident status.</span></EmptyState> :
      <div className="split-layout"><section className="panel incident-list"><div className="incident-list-head"><span>INCIDENT</span><span>LOCATION</span><span>SEVERITY</span><span>STATUS</span></div>{rows.map((incident, index) => <button className={index === selected ? "selected" : ""} onClick={() => setSelected(index)} key={incident.incidentId}>
        <div><code>{incident.incidentId}</code><b>{incident.title}</b><small>{incident.eventCount} correlated events · updated {new Date(incident.lastEventTime).toLocaleTimeString()}</small></div><span>{incident.location.name}</span><div><SeverityBadge value={incident.severityLevel}/><small>{incident.severityScore}/100</small></div><StatusBadge value={incident.status}/>
      </button>)}</section>{item && <aside className="panel incident-preview"><div className={`preview-band ${item.severityLevel.toLowerCase()}`}/><code>{item.incidentId}</code><h2>{item.title}</h2><p>{item.location.name}</p><div className="score-readout"><strong>{item.severityScore}</strong><span>/ 100<br/><SeverityBadge value={item.severityLevel}/></span></div><dl><div><dt>STARTED</dt><dd>{new Date(item.firstEventTime).toLocaleTimeString()}</dd></div><div><dt>LAST UPDATE</dt><dd>{new Date(item.lastEventTime).toLocaleTimeString()}</dd></div><div><dt>EVENTS</dt><dd>{item.eventCount}</dd></div><div><dt>SERVICES</dt><dd>{item.targetServices.length}</dd></div></dl><h3>SERVICE DELIVERY</h3>{item.deliveries.length ? item.deliveries.map((delivery) => <div className="delivery-row" key={delivery.service}><b>{delivery.service}</b><StatusBadge value={delivery.status}/></div>) : <p className="muted">Delivery summary available in detail view.</p>}<button className="primary-button" onClick={() => navigate(`/incidents/${item.incidentId}`)}>Open incident command →</button></aside>}</div>}
  </>;
}
