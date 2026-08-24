"use client";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import type { Incident } from "../types";
export function CityMap({incidents,compact=false,visible=incidents.length}:{incidents:Incident[];compact?:boolean;visible?:number}){
 const nav=useNavigate(); const [selected,setSelected]=useState(incidents[0]);
 return <div className={`city-map ${compact?'compact':''}`}>
  <div className="road r1"/><div className="road r2"/><div className="road r3"/><div className="road r4"/>
  <span className="district d1">CIVIL LINES</span><span className="district d2">SITABULDI</span><span className="district d3">DHARAMPETH</span><span className="district d4">WARDHA ROAD</span><span className="district d5">MANISH NAGAR</span>
  {incidents.slice(0,visible).map((x,i)=><button key={x.incidentId} onClick={()=>setSelected(x)} className={`marker ${x.severityLevel.toLowerCase()} map-m${i+1}`} aria-label={`${x.title} at ${x.location.name}`}>{x.severityLevel==='CRITICAL'?'!':x.severityLevel==='HIGH'?'▲':'●'}</button>)}
  {selected&&<div className="map-callout"><span>{selected.title.toUpperCase()}</span><b>{selected.incidentId} · {selected.location.name}</b><div><strong>{selected.severityLevel} — {selected.severityScore}</strong><small>{selected.eventCount} correlated events</small></div><button onClick={()=>nav(`/incidents/${selected.incidentId}`)}>View incident →</button></div>}
  <div className="map-legend"><span><i className="critical-dot"/>Critical 3</span><span><i className="high-dot"/>High 6</span><span><i className="normal-dot"/>Other 15</span></div>
 </div>
}
