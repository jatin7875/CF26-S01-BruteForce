"use client";

import { memo } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { ActivityChart } from "../components/Charts";
import { CityMap } from "../components/CityMap";
import { EmptyState, LoadingRows, MetricStrip, PageHeader, SeverityBadge } from "../components/Common";
import { useRealtime } from "../realtime/RealtimeProvider";
import { cityApi } from "../services/api";
import type { CityEvent, Incident } from "../types";

const IncidentRow = memo(function IncidentRow({ incident, onClick }: { incident: Incident, onClick: () => void }) {
  return (
    <button onClick={onClick} className={`incident-row ${incident.severityLevel.toLowerCase()}`}>
      <div>
        <code>{incident.incidentId}</code>
        <b>{incident.title}</b>
        <small>{incident.location.name} · {new Date(incident.lastEventTime).toLocaleTimeString()}</small>
      </div>
      <div>
        <SeverityBadge value={incident.severityLevel}/>
        <strong>{incident.severityScore}</strong>
      </div>
    </button>
  );
});

export function OverviewPage() {
  const nav = useNavigate();
  const {status:socketStatus} = useRealtime();
  const {data:summary,isError,refetch} = useQuery({queryKey:["dashboard"],queryFn:cityApi.getDashboardSummary});
  const {data:incidents} = useQuery({queryKey:["incidents"],queryFn:cityApi.getIncidents,refetchInterval:30_000});
  const {data:events=[]} = useQuery({queryKey:["events"],queryFn:cityApi.getEvents});
  const {data:liveMarkers=[]} = useQuery<CityEvent[]>({queryKey:["liveEventMarkers"],queryFn:async()=>[],staleTime:Infinity});
  const {data:metrics} = useQuery({queryKey:["metrics"],queryFn:cityApi.getMetrics});
  const primary = incidents?.find(item=>item.severityLevel==="CRITICAL"&&item.status!=="RESOLVED") ?? incidents?.[0];
  if (isError) return <EmptyState><b>Unable to load the operational overview.</b><button className="secondary-button" onClick={()=>refetch()}>Retry API connection</button></EmptyState>;
  return <>
    <PageHeader eyebrow="OPERATIONS OVERVIEW" title="City operational picture" actions={<div className={`updated socket-${socketStatus.toLowerCase()}`}>EVENT FABRIC · {socketStatus}</div>}/>
    <MetricStrip items={[
      {label:"INCOMING / SEC",value:metrics?.ingestion.incomingPerSecond??"—",note:"accepted + rejected + duplicate"},
      {label:"ACTIVE INCIDENTS",value:summary?.activeIncidents??"—",note:"from PostgreSQL"},
      {label:"CRITICAL",value:summary?.criticalIncidents??"—",note:"unresolved incidents"},
      {label:"DUPLICATES",value:summary?.duplicateEvents??"—",note:"suppressed safely"},
      {label:"SERVICES ONLINE",value:summary?`${summary.onlineServices} / ${summary.totalServices}`:"—",note:"persisted health"},
      {label:"KAFKA LAG",value:metrics?.kafka.consumerLag??summary?.consumerLag??"—",note:`${metrics?.kafka.activeConsumers??"—"} active consumer`},
    ]}/>
    <div className="overview-grid">
      <section className="panel map-panel"><div className="panel-head"><div><span>LIVE CITY MAP</span><small>{liveMarkers.length} real-time event markers · {incidents?.length??0} persisted incidents</small></div><div><button>Layers</button><button>Reset view</button></div></div>{incidents?<CityMap incidents={incidents} events={liveMarkers}/>:<LoadingRows/>}</section>
      <section className="panel incident-panel"><div className="panel-head"><div><span>PRIORITY INCIDENTS</span><small>Loaded from FastAPI</small></div><button onClick={()=>nav("/incidents")}>View all</button></div>{incidents?.slice(0,3).map(x=><IncidentRow key={x.incidentId} incident={x} onClick={()=>nav(`/incidents/${x.incidentId}`)} />)}{primary&&<div className="dispatch"><span>SERVICE DELIVERY · {primary.incidentId}</span>{primary.deliveries.map(d=><div key={d.service}><b>{d.service}</b><small className={d.status==="PENDING"?"pending":""}>{d.status}</small></div>)}</div>}</section>
    </div>
    <div className="lower-grid">
      <section className="panel"><div className="panel-head"><div><span>EVENT ACTIVITY</span><small>PostgreSQL events grouped by minute</small></div><button>All categories</button></div><div className="chart-pad">{metrics&&<ActivityChart data={metrics.activity}/>}</div></section>
      <section className="panel"><div className="panel-head"><div><span>LIVE EVENT STREAM</span><small>REST snapshot + WebSocket updates</small></div><span className={`live-dot socket-text-${socketStatus.toLowerCase()}`}>● {socketStatus}</span></div><div className="event-feed">{events.slice(0,6).map(x=><button key={x.eventId} onClick={()=>nav("/events")}><time>{new Date(x.eventTime).toLocaleTimeString()}</time><b>{x.category}</b><span>{x.eventType}</span><small>{x.location.name}</small></button>)}</div></section>
    </div>
  </>;
}
