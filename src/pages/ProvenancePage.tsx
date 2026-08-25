"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Check, ChevronDown, Search } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { EmptyState, LoadingRows, PageHeader, StatusBadge } from "../components/Common";
import { cityApi } from "../services/api";

export function ProvenancePage() {
  const [searchParams] = useSearchParams();
  const initialEvent = searchParams.get("event") || "";
  const [input, setInput] = useState(initialEvent);
  const [eventId, setEventId] = useState(initialEvent);
  const [selected, setSelected] = useState(0);
  const recent = useQuery({queryKey:["events"],queryFn:cityApi.getEvents});
  const recentEvents = recent.data?.filter(item=>item.kafkaTopic).slice(0,3).map(item=>item.eventId) ?? recent.data?.slice(0,3).map(item=>item.eventId) ?? [];
  const effectiveEventId = eventId || recentEvents[0] || "";
  const provenance = useQuery({ queryKey: ["provenance", effectiveEventId], queryFn: () => cityApi.getProvenance(effectiveEventId), enabled:Boolean(effectiveEventId) });
  const event = useQuery({ queryKey: ["event", effectiveEventId], queryFn: () => cityApi.getEventById(effectiveEventId), enabled:Boolean(effectiveEventId) });
  const trace = (next = input || effectiveEventId) => {
    const normalized = next.trim().toUpperCase();
    if (normalized) { setInput(normalized); setSelected(0); setEventId(normalized); }
  };
  const steps = provenance.data ?? [];

  return <>
    <PageHeader eyebrow="TRACE & AUDIT" title="Event Provenance Explorer" subtitle="Inspect persisted validation, Kafka, deduplication, intelligence, routing, and delivery stages"/>
    <section className="panel provenance-search"><label><Search size={15}/><input value={input || effectiveEventId} onChange={(change) => setInput(change.target.value)} onKeyDown={(key) => { if (key.key === "Enter") trace(); }}/><button onClick={() => trace()}>Trace event</button></label><div><span>RECENT</span>{recentEvents.map((id) => <button onClick={() => trace(id)} key={id}>{id}</button>)}</div></section>
    {!effectiveEventId || provenance.isLoading || event.isLoading ? <LoadingRows/> : provenance.isError || event.isError ? <EmptyState><b>Event {effectiveEventId} could not be traced.</b><span>Confirm the event ID or run the controlled demo scenario first.</span></EmptyState> : <>
      <div className="trace-summary"><div><span>EVENT</span><code>{event.data?.eventId}</code></div><div><span>TYPE</span><b>{event.data?.eventType}</b></div><div><span>INCIDENT</span><code>{event.data?.correlationId ?? "NOT LINKED"}</code></div><div><span>PIPELINE</span><b>{event.data?.kafkaTopic?"REST → KAFKA → REDIS → POSTGRES":"HISTORICAL IMPORT"}</b></div><div><span>RESULT</span><StatusBadge value="SUCCESS"/></div></div>
      <div className="provenance-layout"><section className="provenance-flow">{steps.map((step, index) => <div key={`${step.component}-${index}`} className="flow-wrap"><button className={`flow-node ${selected === index ? "selected" : ""}`} onClick={() => setSelected(index)}><span className="flow-index">{index + 1}</span><div><small>{step.component}</small><b>{step.action}</b><span>{new Date(step.time).toLocaleTimeString()} · {step.duration}</span></div><i><Check size={12}/></i></button>{index < steps.length - 1 && <ChevronDown className="flow-arrow" size={17}/>}</div>)}</section>{steps[selected] && <aside className="panel node-inspector"><span>PROCESSING STEP {selected + 1}</span><h2>{steps[selected].component}</h2><StatusBadge value={steps[selected].status}/><dl><div><dt>OPERATION</dt><dd>{steps[selected].action}</dd></div><div><dt>TIMESTAMP</dt><dd>{new Date(steps[selected].time).toLocaleString()}</dd></div><div><dt>DURATION</dt><dd>{steps[selected].duration}</dd></div><div><dt>DETAIL</dt><dd>{steps[selected].detail}</dd></div></dl><h3>PHASE 4 CONTEXT</h3><pre>{JSON.stringify({ schemaVersion: event.data?.schemaVersion, isLate: event.data?.isLate, processingMs: event.data?.processingDurationMs, correlationScore: event.data?.correlationScore, kafka: steps[selected].kafka }, null, 2)}</pre></aside>}</div>
    </>}
  </>;
}
