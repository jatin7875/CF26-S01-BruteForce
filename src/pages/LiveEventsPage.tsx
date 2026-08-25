"use client";

import { memo, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ShieldCheck, Search, X } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { EmptyState, LoadingRows, PageHeader, SeverityBadge, StatusBadge } from "../components/Common";
import { useRealtime } from "../realtime/RealtimeProvider";
import { cityApi } from "../services/api";
import type { CityEvent, Severity } from "../types";

const categories = ["ALL", "TRAFFIC", "EMERGENCY", "WEATHER", "CITIZEN", "UTILITY", "TRANSPORT"] as const;

export const SourceModeBadge = ({ mode }: { mode?: string }) => {
  if (!mode) return null;
  const label = mode.replace("_", " ");
  const style = mode === "REAL_API" ? { color: "#137333", background: "#E6F4EA" } 
              : mode === "USER_REPORTED" ? { color: "#1A73E8", background: "#E8F0FE" }
              : { color: "#B06000", background: "#FEF7E0" };
  return <span style={{ padding: "2px 6px", borderRadius: "4px", fontSize: "10px", fontWeight: 600, marginLeft: "6px", ...style }}>{label}</span>;
}

const EventRow = memo(function EventRow({ event, onClick }: { event: CityEvent, onClick: () => void }) {
  return (
    <tr onClick={onClick}>
      <td><time>{new Date(event.eventTime).toLocaleTimeString()}</time></td>
      <td><code>{event.eventId}</code></td>
      <td><b>{event.eventType}</b><small>{event.category}</small></td>
      <td>{event.source}<br/><SourceModeBadge mode={event.sourceMode} /></td>
      <td>{event.location.name}</td>
      <td style={{textAlign: "center"}}><SeverityBadge value={event.severity}/></td>
      <td><code>{event.correlationId ?? "—"}</code></td>
      <td style={{textAlign: "center"}}><StatusBadge value={event.status}/></td>
    </tr>
  );
});

export function LiveEventsPage() {
  const navigate = useNavigate();
  const { status: socketStatus } = useRealtime();
  const [category, setCategory] = useState<(typeof categories)[number]>("ALL");
  const [severity, setSeverity] = useState<Severity | "ALL">("ALL");
  const [status, setStatus] = useState<CityEvent["status"] | "ALL">("ALL");
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState<CityEvent>();
  const { data = [], isLoading, isError, refetch } = useQuery({
    queryKey: ["events"],
    queryFn: cityApi.getEvents,
  });
  const rows = useMemo(() => {
    const term = search.trim().toLowerCase();
    return data.filter((event) =>
      (category === "ALL" || event.category === category) &&
      (severity === "ALL" || event.severity === severity) &&
      (status === "ALL" || event.status === status) &&
      [event.eventId, event.eventType, event.source, event.location.name, event.correlationId]
        .join(" ")
        .toLowerCase()
        .includes(term),
    ).slice(0, 50);
  }, [data, category, severity, status, search]);

  return <>
    <PageHeader
      eyebrow="EVENT FABRIC"
      title="Live Events"
      subtitle="Kafka → Redis deduplication → correlation → routing → one live WebSocket connection"
      actions={<div className="run-actions">
        <span className="producer-secured" title="Run backend/scripts/run_demo.py to send authenticated producer events"><ShieldCheck size={13}/>PRODUCER API SECURED</span>
        <span className={`live-indicator socket-${socketStatus.toLowerCase()}`}><i/>{socketStatus==="CONNECTED"?"LIVE STREAM":socketStatus}</span>
      </div>}
    />
    <section className="panel filter-panel">
      <div className="category-tabs">{categories.map((item) => <button className={category === item ? "active" : ""} onClick={() => setCategory(item)} key={item}>{item}</button>)}</div>
      <label className="search-box"><Search size={14}/><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search event ID, type, source or location"/></label>
      <select aria-label="Severity" value={severity} onChange={(event) => setSeverity(event.target.value as Severity | "ALL")}>
        <option value="ALL">All severity</option><option value="CRITICAL">Critical</option><option value="HIGH">High</option><option value="MEDIUM">Medium</option><option value="LOW">Low</option>
      </select>
      <select aria-label="Status" value={status} onChange={(event) => setStatus(event.target.value as CityEvent["status"] | "ALL")}>
        <option value="ALL">All status</option><option value="RECEIVED">Received</option><option value="PROCESSED">Processed</option><option value="VALIDATED">Validated</option><option value="REJECTED">Rejected</option>
      </select>
    </section>
    <section className="panel table-panel">
      {isLoading ? <LoadingRows/> : isError ? <EmptyState><b>Unable to load events from CityPulse API.</b><button className="secondary-button" onClick={() => refetch()}>Retry</button></EmptyState> : rows.length ?
        <div className="table-scroll"><table><thead><tr>{["Time", "Event ID", "Type", "Source", "Location", "Severity", "Incident", "Status"].map((item) => <th style={item==="Severity"||item==="Status"?{textAlign:"center"}:{}} key={item}>{item}</th>)}</tr></thead><tbody>{rows.map((event) => <EventRow key={event.eventId} event={event} onClick={() => setSelected(event)} />)}</tbody></table></div> : <EmptyState><b>No events match these filters.</b><span>Adjust the category, status, severity, or search query.</span></EmptyState>}
    </section>
    {selected && <div className="drawer-backdrop" onClick={() => setSelected(undefined)}><aside className="event-drawer" onClick={(event) => event.stopPropagation()}>
      <button className="drawer-close" aria-label="Close event details" onClick={() => setSelected(undefined)}><X/></button><p>EVENT DETAILS</p><code>{selected.eventId}</code><h2>{selected.eventType.replaceAll("_", " ")}</h2><SeverityBadge value={selected.severity}/>
      <dl>{[["SOURCE", <>{selected.source} <SourceModeBadge mode={selected.sourceMode} /></>], ["PROVIDER", selected.provider ?? "—"], ["FRESHNESS", selected.dataFreshnessSeconds ? `${selected.dataFreshnessSeconds}s ago` : "—"], ["EVENT TIME", new Date(selected.eventTime).toLocaleString()], ["RECEIVED", new Date(selected.receivedAt).toLocaleString()], ["LOCATION", selected.location.name], ["SCHEMA", `v${selected.schemaVersion}`], ["KAFKA", selected.kafkaTopic ? `${selected.kafkaTopic} · p${selected.kafkaPartition} · o${selected.kafkaOffset}` : "Legacy event"], ["INCIDENT", selected.correlationId ?? "—"], ["CORRELATION", selected.correlationScore === undefined ? "—" : `${selected.correlationScore} · ${selected.correlationReasons?.join(" · ")}`], ["TIMING", selected.isLate ? `LATE · ${selected.latenessSeconds}s` : `ON TIME · ${selected.processingDurationMs ?? "—"}ms processing`], ["STATUS", selected.status]].map(([label, value]) => <div key={label as string}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
      <h3>RAW PAYLOAD</h3><pre>{JSON.stringify(selected.payload, null, 2)}</pre><div className="drawer-actions"><button onClick={() => navigate(`/provenance?event=${selected.eventId}`)}>View provenance →</button>{selected.correlationId && <button onClick={() => navigate(`/incidents/${selected.correlationId}`)}>View incident →</button>}</div>
    </aside></div>}
  </>;
}
