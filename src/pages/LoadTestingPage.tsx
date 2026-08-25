"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { DatabaseZap } from "lucide-react";
import { PerformanceChart } from "../components/Charts";
import { EmptyState, LoadingRows, MetricStrip, PageHeader, StatusBadge } from "../components/Common";
import { cityApi } from "../services/api";
import type { LoadPoint } from "../types";

const tabs = [["Baseline","BASELINE"],["Moderate","MODERATE"],["Stress","STRESS"],["Scale-Out","SCALE_OUT"],["Failure","FAILURE"]] as const;

export function LoadTestingPage(){
  const {data=[],isLoading,isError,refetch}=useQuery({queryKey:["load-tests"],queryFn:cityApi.getLoadTests});
  const [scenario,setScenario]=useState<(typeof tabs)[number][1]>("BASELINE");
  const runs=useMemo(()=>data.filter(run=>run.scenario===scenario),[data,scenario]); const selected=runs[0];
  const points:LoadPoint[]=useMemo(()=>selected?(selected.samples.length?selected.samples:[{time:"summary",requests:selected.requestsPerSecond,latency:selected.p95LatencyMs,processed:selected.processedPerSecond,lag:selected.consumerLag,errors:Number((selected.errorRate*100).toFixed(3))}]):[],[selected]);
  if(isLoading)return <LoadingRows/>;
  if(isError)return <EmptyState><b>Measured load-test results could not be loaded.</b><button className="secondary-button" onClick={()=>refetch()}>Retry</button></EmptyState>;
  return <><PageHeader eyebrow="PERFORMANCE LAB" title="Load Testing" subtitle="Stored k6 evidence from authenticated runs—no browser-generated telemetry" actions={<div className="run-actions"><StatusBadge value={selected?.status??"NO DATA"}/><span className="producer-secured"><DatabaseZap size={13}/>K6 RESULT STORE</span></div>}/><div className="scenario-tabs">{tabs.map(([label,value])=><button onClick={()=>setScenario(value)} className={scenario===value?"active":""} key={value}>{label}</button>)}</div>
  {!selected?<EmptyState><b>No {scenario.replaceAll("_"," ").toLowerCase()} run has been recorded yet.</b><span>Execute <code>python scripts/run_load_test.py --scenario {scenario.toLowerCase().replaceAll("_","-")}</code>; the runner imports the measured k6 summary.</span></EmptyState>:<>
  <MetricStrip items={[{label:"REQUESTS / SEC",value:selected.requestsPerSecond.toFixed(1),note:`${selected.virtualUsers} measured VUs`},{label:"P95 LATENCY",value:`${selected.p95LatencyMs.toFixed(1)} ms`,note:`average ${selected.averageLatencyMs.toFixed(1)} ms`},{label:"ERROR RATE",value:`${(selected.errorRate*100).toFixed(2)}%`,note:"k6 HTTP failures"},{label:"PROCESSED / SEC",value:selected.processedPerSecond.toFixed(1),note:"backend observation"},{label:"CONSUMER LAG",value:selected.consumerLag,note:`${selected.consumerCount} consumer${selected.consumerCount===1?"":"s"}`},{label:"DUPLICATES",value:selected.duplicateCount,note:"suppressed safely"}]}/>
  <div className="performance-grid">{[["REQUESTS / SEC","requests","#1679b9"],["P95 LATENCY (MS)","latency","#d07a19"],["PROCESSED EVENTS / SEC","processed","#26815d"],["CONSUMER LAG","lag","#a23f3f"]].map(([title,key,color])=><section className="panel" key={key}><div className="panel-head"><div><span>{title}</span><small>{selected.runId} · measured {new Date(selected.startedAt).toLocaleString()}</small></div></div><div className="chart-pad"><PerformanceChart data={points} dataKey={key} color={color}/></div></section>)}</div>
  <section className="panel measured-runs"><div className="panel-head"><div><span>RECORDED RUNS</span><small>Comparable engineering evidence for {scenario.replaceAll("_"," ")}</small></div></div><div className="table-scroll"><table><thead><tr><th>Run</th><th>Started</th><th>VUs</th><th>Consumers</th><th>Req/s</th><th>Processed/s</th><th>p95</th><th>Lag</th><th>Error</th></tr></thead><tbody>{runs.map(run=><tr key={run.runId}><td><code>{run.runId}</code></td><td>{new Date(run.startedAt).toLocaleString()}</td><td>{run.virtualUsers}</td><td>{run.consumerCount}</td><td>{run.requestsPerSecond.toFixed(1)}</td><td>{run.processedPerSecond.toFixed(1)}</td><td>{run.p95LatencyMs.toFixed(1)} ms</td><td>{run.consumerLag}</td><td>{(run.errorRate*100).toFixed(2)}%</td></tr>)}</tbody></table></div></section></>}
  </>;
}
