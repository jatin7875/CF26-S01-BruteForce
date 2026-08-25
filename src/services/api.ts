import type { CityEvent, CityService, DashboardSummary, DataSource, Incident, LoadTestRun, OperationalMetrics, ProvenanceStep, ReplaySession } from "../types";
import { http } from "./http";

type Page<T> = { items:T[]; page:number; pageSize:number; total:number };
type BackendIncident = Incident & { events?:CityEvent[]; severityContributors?:{name:string;score:number}[] };

function normalizeIncident(item: BackendIncident): Incident {
  const events = item.events ?? [];
  return { ...item, deliveries:item.deliveries??[], timeline:events.map(event=>({time:event.eventTime,category:event.category,title:event.eventType.replaceAll("_"," "),source:event.source,severity:event.severity,eventId:event.eventId,isLate:event.isLate,correlationScore:event.correlationScore,correlationReasons:event.correlationReasons})), eventCount:item.eventCount??events.length, targetServices:item.targetServices??[] };
}

export const cityApi = {
  getHealth: () => http.get<{status:string;service:string;database:string;kafka:string;redis:string;websocket:string;websocketClients:number;components:Record<string,{status:string;required?:boolean;clients?:number}>}>("/health"),
  getDashboardSummary: () => http.get<DashboardSummary>("/dashboard/summary"),
  getEvents: async () => (await http.get<Page<CityEvent>>("/events?page=1&pageSize=100")).items,
  getEventById: (id:string) => http.get<CityEvent>(`/events/${id}`),
  getIncidents: async () => (await http.get<Page<BackendIncident>>("/incidents?page=1&pageSize=100")).items.map(normalizeIncident),
  getIncidentById: async (id:string) => normalizeIncident(await http.get<BackendIncident>(`/incidents/${id}`)),
  getServices: () => http.get<CityService[]>("/services"),
  getDataSources: () => http.get<DataSource[]>("/data-sources"),
  updateServiceStatus: (id:string,status:CityService["status"]) => http.patch<CityService>(`/services/${id}/status`,{status}),
  getProvenance: (eventId:string) => http.get<{eventId:string;steps:ProvenanceStep[]}>(`/events/${eventId}/provenance`).then(data=>data.steps),
  getReplayData: async (incidentId:string) => { const data=await http.get<{incident:BackendIncident;events:CityEvent[]}>(`/replay/incidents/${incidentId}`); return {incident:normalizeIncident({...data.incident,events:data.events}),events:data.events}; },
  createReplay: (incidentId:string,startTime:string,endTime:string,speed:number) => http.post<ReplaySession>("/replay",{incidentId,startTime,endTime,speed}),
  getReplay: (replayId:string) => http.get<ReplaySession>(`/replay/${replayId}`),
  playReplay: (replayId:string) => http.post<ReplaySession>(`/replay/${replayId}/play`,{}),
  pauseReplay: (replayId:string) => http.post<ReplaySession>(`/replay/${replayId}/pause`,{}),
  seekReplay: (replayId:string,eventTime:string) => http.post<ReplaySession>(`/replay/${replayId}/seek`,{eventTime}),
  stopReplay: (replayId:string) => http.post<ReplaySession>(`/replay/${replayId}/stop`,{}),
  setReplaySpeed: (replayId:string,speed:number) => http.post<ReplaySession>(`/replay/${replayId}/speed`,{speed}),
  getMetrics: async () => { const metrics=await http.get<OperationalMetrics>("/metrics"); return {...metrics,activity:metrics.eventActivity.map(point=>({time:point.timestamp,all:point.events}))}; },
  getLoadTests: () => http.get<LoadTestRun[]>("/load-tests?limit=100"),
};
