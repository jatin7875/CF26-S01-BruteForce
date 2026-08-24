import { activity, events, incidents, loadPoints, provenance, services } from "../mock/data";
const wait=<T,>(value:T)=>new Promise<T>(resolve=>setTimeout(()=>resolve(structuredClone(value)),180));
export const cityApi={
 getDashboardSummary:()=>wait({eventsPerSec:824,active:18,critical:3,duplicates:127,servicesOnline:11,consumerLag:24}),
 getEvents:()=>wait(events), getEventById:(id:string)=>wait(events.find(e=>e.eventId===id)),
 getIncidents:()=>wait(incidents), getIncidentById:(id:string)=>wait(incidents.find(i=>i.incidentId===id)),
 getServices:()=>wait(services), getProvenance:()=>wait(provenance), getReplayData:()=>wait({incident:incidents[0],events:events.slice(0,5).reverse()}),
 getMetrics:()=>wait({activity,loadPoints})
};
