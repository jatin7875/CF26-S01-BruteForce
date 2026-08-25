"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, GitBranch, History } from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";
import { CityMap } from "../components/CityMap";
import { EmptyState, LoadingRows, SeverityBadge, StatusBadge } from "../components/Common";
import { cityApi } from "../services/api";

function durationLabel(start: string, end: string) {
  const totalSeconds = Math.max(0, Math.round((new Date(end).getTime() - new Date(start).getTime()) / 1_000));
  return `${Math.floor(totalSeconds / 60)}m ${String(totalSeconds % 60).padStart(2, "0")}s`;
}

export function IncidentDetailPage() {
  const { incidentId = "INC-401" } = useParams();
  const navigate = useNavigate();
  const { data, isLoading, isError, refetch } = useQuery({ queryKey: ["incident", incidentId], queryFn: () => cityApi.getIncidentById(incidentId), refetchInterval: 10_000 });
  if (isLoading) return <LoadingRows/>;
  if (isError) return <EmptyState><b>Incident {incidentId} could not be loaded.</b><button className="secondary-button" onClick={() => refetch()}>Retry</button></EmptyState>;
  if (!data) return <EmptyState><b>Incident not found.</b></EmptyState>;
  const contributors = data.severityContributors ?? [];
  const delivered = data.deliveries.filter((delivery) => delivery.status === "DELIVERED").length;

  return <>
    <button className="back-button" onClick={() => navigate("/incidents")}><ArrowLeft size={14}/>Incident center</button>
    <div className="incident-hero"><div><code>{data.incidentId}</code><h1>{data.title}</h1><p>{data.location.name}</p></div><div className="incident-hero-state"><SeverityBadge value={data.severityLevel}/><strong>{data.severityScore}<small>/100</small></strong><StatusBadge value={data.status}/>{data.confidenceStatus && <span style={{ padding: "4px 8px", background: "var(--border)", borderRadius: "4px", fontSize: "10px", fontWeight: "bold", marginLeft: "8px", textTransform: "uppercase" }}>{data.confidenceStatus}</span>}</div><div className="hero-actions"><button onClick={() => navigate(`/replay?incident=${data.incidentId}`)}><History size={14}/>Replay incident</button><button onClick={() => navigate(`/provenance?event=${data.timeline[0]?.eventId ?? ""}`)}><GitBranch size={14}/>View provenance</button></div></div>
    <div className="summary-strip">{[["STARTED", new Date(data.firstEventTime).toLocaleTimeString()], ["LAST EVENT", new Date(data.lastEventTime).toLocaleTimeString()], ["DURATION", durationLabel(data.firstEventTime, data.lastEventTime)], ["RELATED EVENTS", data.eventCount], ["SERVICES", data.targetServices.length], ["DELIVERY", `${delivered} / ${data.deliveries.length}`]].map(([label, value]) => <div key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>
    <div className="detail-grid"><section className="panel"><div className="panel-head"><div><span>INCIDENT AREA</span><small>{data.location.name} operational zone · {data.incidentType?.replaceAll("_", " ")}</small></div></div><CityMap incidents={[data]} compact/></section><section className="panel severity-panel"><div className="panel-head"><div><span>DETERMINISTIC SEVERITY</span><small>Persisted rule contributors · capped at 100</small></div></div><div className="severity-score"><strong>{data.severityScore}</strong><span>/ 100<br/><SeverityBadge value={data.severityLevel}/></span></div><div className="severity-track"><i style={{ width: `${data.severityScore}%` }}/></div>{contributors.length ? contributors.map((contributor) => <div className="contributor" key={contributor.name}><span>{contributor.name}</span><b>+{contributor.score}</b></div>) : <p className="muted">No severity rule contributed points.</p>}</section></div>
    <section className="panel timeline-panel"><div className="panel-head"><div><span>INCIDENT TIMELINE</span><small>Ordered by event time · {data.timeline.length} persisted events</small></div></div><div className="timeline">{data.timeline.map((entry, index) => <article key={entry.eventId}><div className={`timeline-node severity-${entry.severity.toLowerCase()}`}>{index + 1}</div><time>{new Date(entry.time).toLocaleTimeString()}</time><div><b>{entry.title}{entry.isLate ? " · LATE" : ""}</b><span>{entry.category} · {entry.source}{entry.correlationScore !== undefined ? ` · match ${entry.correlationScore}` : ""}</span><code title={entry.correlationReasons?.join(" · ")}>{entry.eventId}</code></div><SeverityBadge value={entry.severity}/></article>)}</div></section>
  </>;
}
