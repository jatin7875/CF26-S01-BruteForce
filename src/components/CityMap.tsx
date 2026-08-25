"use client";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import type { CityEvent, Incident } from "../types";
const clamp=(value:number)=>Math.max(7,Math.min(93,value));
const eventPosition=(event:CityEvent)=>({left:`${clamp(7+((event.location.lng-79)/.2)*86)}%`,top:`${clamp(7+((21.22-event.location.lat)/.17)*86)}%`});
export function CityMap({incidents,events=[],compact=false,visible=incidents.length}:{incidents:Incident[];events?:CityEvent[];compact?:boolean;visible?:number}){
 const nav=useNavigate(); const [selected,setSelected]=useState(incidents[0]);
 return <div className={`city-map ${compact?'compact':''}`}>
  <div className="road r1"/><div className="road r2"/><div className="road r3"/><div className="road r4"/>
  <span className="district d1">CIVIL LINES</span><span className="district d2">SITABULDI</span><span className="district d3">DHARAMPETH</span><span className="district d4">WARDHA ROAD</span><span className="district d5">MANISH NAGAR</span>
  {incidents.slice(0,visible).map((x,i)=><button key={x.incidentId} onClick={()=>setSelected(x)} className={`marker ${x.severityLevel.toLowerCase()} map-m${i+1}`} aria-label={`${x.title} at ${x.location.name}`}>{x.severityLevel==='CRITICAL'?'!':x.severityLevel==='HIGH'?'▲':'●'}</button>)}
  {events.slice(0,24).map(event=><span key={event.eventId} className={`live-event-marker ${event.severity.toLowerCase()}`} style={eventPosition(event)} title={`${event.eventType} · ${event.location.name}`}/>) }
  {selected&&<div className="map-callout"><span>{selected.title.toUpperCase()}</span><b>{selected.incidentId} · {selected.location.name}</b><div><strong>{selected.severityLevel} — {selected.severityScore}</strong><small>{selected.eventCount} correlated events</small>{selected.confidenceStatus&&<small style={{display:"block",marginTop:"4px",color:"#60a5fa"}}>Confidence: {selected.confidenceStatus}</small>}</div><button onClick={()=>nav(`/incidents/${selected.incidentId}`)}>View incident →</button></div>}
  <div className="map-legend"><span><i className="critical-dot"/>Critical</span><span><i className="high-dot"/>High</span><span><i className="normal-dot"/>Other</span><span><i className="live-dot-key"/>Live event</span></div>
 </div>
}
