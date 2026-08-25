"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Pause, Play, RotateCcw, SkipBack, SkipForward, Square, StepBack, StepForward } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { CityMap } from "../components/CityMap";
import { EmptyState, LoadingRows, PageHeader, SeverityBadge, StatusBadge } from "../components/Common";
import { useRealtime } from "../realtime/RealtimeProvider";
import { cityApi } from "../services/api";
import type { ReplaySession } from "../types";

function localInput(iso:string):string {
  const date = new Date(iso); const offset = date.getTimezoneOffset() * 60_000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 19);
}

export function ReplayPage() {
  const [searchParams] = useSearchParams();
  const canOperate = true;
  const {replayEvent} = useRealtime();
  const incidents = useQuery({queryKey:["incidents"],queryFn:cityApi.getIncidents});
  const [incidentId,setIncidentId] = useState(searchParams.get("incident") || "");
  const effectiveIncidentId=incidentId||incidents.data?.[0]?.incidentId||"";
  const source = useQuery({queryKey:["replay-source",effectiveIncidentId],queryFn:()=>cityApi.getReplayData(effectiveIncidentId),enabled:Boolean(effectiveIncidentId)});
  const [startTime,setStartTime]=useState(""); const [endTime,setEndTime]=useState(""); const [speed,setSpeed]=useState(1);
  const [session,setSession]=useState<ReplaySession|null>(null); const [busy,setBusy]=useState(false); const [error,setError]=useState("");
  const activeFrame = replayEvent?.replayId===session?.replayId ? replayEvent : null;
  const activeSession=activeFrame?.session??session;
  const index = activeFrame?.state.eventCount ?? activeSession?.currentIndex ?? 0;
  const shown = useMemo(()=>source.data?.events.slice(0,index)??[],[source.data?.events,index]);
  const state = activeFrame?.state;
  const score = state?.severityScore ?? 0;
  const level = state?.severityLevel ?? "LOW";
  const routed = state?.targetServices ?? [];
  const effectiveStart=startTime||(source.data?.events[0]?localInput(source.data.events[0].eventTime):""); const effectiveEnd=endTime||(source.data?.events.at(-1)?localInput(source.data.events.at(-1)!.eventTime):"");
  const create = async() => cityApi.createReplay(effectiveIncidentId,new Date(effectiveStart).toISOString(),new Date(effectiveEnd).toISOString(),speed);
  const act = async(action:(id:string)=>Promise<ReplaySession>)=>{setBusy(true);setError("");try{let current=activeSession;if(!current)current=await create();const next=await action(current.replayId);setSession(next)}catch(cause){setError(cause instanceof Error?cause.message:"Replay action failed")}finally{setBusy(false)}};
  const seekIndex=async(next:number)=>{if(!source.data?.events.length)return;const target=next<=0?new Date(Date.parse(source.data.events[0].eventTime)-1).toISOString():source.data.events[Math.min(source.data.events.length-1,next-1)].eventTime;await act((id)=>cityApi.seekReplay(id,target))};
  const markers=shown;
  if(incidents.isLoading||source.isLoading)return <LoadingRows/>;
  if(incidents.isError||source.isError)return <EmptyState><b>Replay source data could not be loaded.</b><button className="secondary-button" onClick={()=>{void incidents.refetch();void source.refetch()}}>Retry</button></EmptyState>;
  if(!effectiveIncidentId||!source.data)return <EmptyState><b>No incident is available for replay.</b></EmptyState>;

  return <>
    <PageHeader eyebrow="TIME-TRAVEL OPERATIONS" title="Replay Studio" subtitle="Database-backed, event-time ordered reconstruction isolated from the live incident pipeline" actions={<div className="run-actions"><StatusBadge value={activeSession?.status??"READY"}/><span className="replay-isolation">LIVE SIDE EFFECTS · DISABLED</span></div>}/>
    <section className="panel replay-config"><label>INCIDENT<select value={effectiveIncidentId} onChange={(event)=>{setIncidentId(event.target.value);setStartTime("");setEndTime("");setSession(null)}}>{incidents.data?.map(item=><option value={item.incidentId} key={item.incidentId}>{item.incidentId} · {item.title}</option>)}</select></label><label>START<input type="datetime-local" step="1" value={effectiveStart} onChange={(event)=>{setStartTime(event.target.value);setSession(null)}}/></label><label>END<input type="datetime-local" step="1" value={effectiveEnd} onChange={(event)=>{setEndTime(event.target.value);setSession(null)}}/></label><div><span>EVENTS</span><b>{source.data.events.length}</b></div><div><span>SESSION</span><code>{activeSession?.replayId??"NOT CREATED"}</code></div></section>
    {error&&<p className="replay-error" role="alert">{error}</p>}
    <div className="replay-grid"><section className="panel map-panel"><div className="panel-head"><div><span>REPLAY MAP</span><small>{index} of {source.data.events.length} historical events emitted</small></div><StatusBadge value="REPLAY"/></div><CityMap incidents={index?[{...source.data.incident,severityScore:score,severityLevel:level,targetServices:routed,eventCount:index}]:[]} events={markers}/></section><section className="panel replay-intel"><div className="panel-head"><div><span>RECONSTRUCTED INTELLIGENCE</span><small>{state?.incidentType?.replaceAll("_"," ")??"Awaiting first event"}</small></div><SeverityBadge value={level}/></div><div className="replay-score"><strong>{score}</strong><span>SEVERITY SCORE</span></div><dl><div><dt>CURRENT EVENT TIME</dt><dd>{activeSession?.currentEventTime?new Date(activeSession.currentEventTime).toLocaleString():"—"}</dd></div><div><dt>CORRELATED EVENTS</dt><dd>{index}</dd></div><div><dt>TARGET SERVICES</dt><dd>{routed.length?routed.join(" · "):"None selected yet"}</dd></div></dl><div className="contributor-list">{state?.severityContributors.map(item=><span key={item.signal}>{item.signal.replaceAll("_"," ")} <b>+{item.points}</b></span>)}</div></section></div>
    <section className="panel replay-controls"><input aria-label="Replay position" disabled={!canOperate} type="range" min={0} max={source.data.events.length} value={index} onChange={(event)=>void seekIndex(Number(event.target.value))}/><div className="transport-controls"><button aria-label="Restart replay" disabled={busy||!canOperate} onClick={()=>void act(async(id)=>{await cityApi.seekReplay(id,new Date(Date.parse(source.data!.events[0].eventTime)-1).toISOString());return cityApi.playReplay(id)})}><RotateCcw/></button><button aria-label="Replay to beginning" disabled={busy||!canOperate} onClick={()=>void seekIndex(0)}><SkipBack/></button><button aria-label="Previous event" disabled={busy||index===0||!canOperate} onClick={()=>void seekIndex(index-1)}><StepBack/></button><button aria-label={activeSession?.status==="RUNNING"?"Pause replay":"Play replay"} disabled={busy||!canOperate} className="play-button" onClick={()=>void act(activeSession?.status==="RUNNING"?cityApi.pauseReplay:cityApi.playReplay)}>{activeSession?.status==="RUNNING"?<Pause/>:<Play/>}</button><button aria-label="Next event" disabled={busy||index>=source.data.events.length||!canOperate} onClick={()=>void seekIndex(index+1)}><StepForward/></button><button aria-label="Replay to end" disabled={busy||!canOperate} onClick={()=>void seekIndex(source.data!.events.length)}><SkipForward/></button><button aria-label="Stop replay" disabled={busy||!activeSession||!canOperate} onClick={()=>void act(cityApi.stopReplay)}><Square/></button></div><div className="speed-control"><span>SPEED</span>{[0.5,1,2,5].map(value=><button disabled={!canOperate} className={speed===value?"active":""} onClick={()=>{setSpeed(value);if(activeSession)void act(id=>cityApi.setReplaySpeed(id,value))}} key={value}>{value}×</button>)}</div></section>
    <section className="panel replay-log"><div className="panel-head"><div><span>LIVE RECONSTRUCTION LOG</span><small>Dedicated REPLAY_EVENT frames · no Kafka republish</small></div></div>{shown.length?shown.map((event,position)=><div key={event.eventId}><time>{new Date(event.eventTime).toLocaleTimeString()}</time><span>{position+1}</span><b>{event.eventType.replaceAll("_"," ")}</b><small>{event.source} · {event.location.name}</small><SeverityBadge value={event.severity}/></div>):<p>Press play to start an isolated replay session.</p>}</section>
  </>;
}
