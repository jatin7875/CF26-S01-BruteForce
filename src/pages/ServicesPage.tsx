"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RotateCw, WifiOff } from "lucide-react";
import { EmptyState, LoadingRows, MetricStrip, PageHeader, StatusBadge } from "../components/Common";
import { cityApi } from "../services/api";
import type { CityService } from "../types";

export function ServicesPage() {
  const queryClient = useQueryClient();
  const canOperate = true;
  const { data: rows = [], isLoading, isError, refetch } = useQuery({ queryKey: ["services"], queryFn: cityApi.getServices, refetchInterval: 10_000 });
  const { data: dataSources = [], isLoading: isLoadingDS } = useQuery({ queryKey: ["dataSources"], queryFn: cityApi.getDataSources, refetchInterval: 10_000 });
  const mutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: CityService["status"] }) => cityApi.updateServiceStatus(id, status),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["services"] }),
  });
  const toggle = async (item: CityService) => {
    if (item.status === "ONLINE") {
      await mutation.mutateAsync({ id: item.serviceId, status: "OFFLINE" });
    } else {
      await mutation.mutateAsync({ id: item.serviceId, status: "RECOVERING" });
      setTimeout(() => mutation.mutate({ id: item.serviceId, status: "ONLINE" }), 1_800);
    }
  };
  return <>
    <PageHeader eyebrow="CONNECTED SYSTEMS" title="Service Health" subtitle="Live delivery state · offline work is retained and recovered automatically" actions={<button className="secondary-button" onClick={() => { refetch(); queryClient.invalidateQueries({ queryKey: ["dataSources"] }); }}><RotateCw size={13}/>Refresh</button>}/>
    <div style={{ padding: "0 2rem", marginBottom: "2rem" }}>
      <h3 style={{ fontSize: "14px", fontWeight: 600, color: "var(--text-secondary)", marginBottom: "1rem", letterSpacing: "0.05em" }}>DATA SOURCES</h3>
      {isLoadingDS ? <LoadingRows/> : (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: "1rem" }}>
          {dataSources.map(ds => (
            <div key={ds.name} style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.5rem" }}>
                <strong style={{ fontSize: "14px", color: "var(--text-primary)" }}>{ds.name}</strong>
                <StatusBadge value={ds.status} />
              </div>
              <div style={{ fontSize: "12px", color: "var(--text-secondary)", display: "flex", justifyContent: "space-between" }}>
                <span style={{ padding: "2px 6px", background: "var(--border)", borderRadius: "4px", color: "var(--text-primary)", fontWeight: 500 }}>{ds.mode.replace("_", " ")}</span>
                <span>{ds.category}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
    <MetricStrip items={[
      { label: "TOTAL SERVICES", value: rows.length, note: "registered consumers" },
      { label: "ONLINE", value: rows.filter((item) => item.status === "ONLINE").length, note: "healthy" },
      { label: "OFFLINE", value: rows.filter((item) => item.status === "OFFLINE").length, note: "requires attention" },
      { label: "PENDING DELIVERIES", value: rows.reduce((total, item) => total + item.pending, 0), note: "retained safely" },
      { label: "TOTAL DELIVERED", value: rows.reduce((total, item) => total + item.delivered, 0).toLocaleString(), note: "persisted count" },
    ]}/>
    {isLoading ? <LoadingRows/> : isError ? <EmptyState><b>Unable to load service health.</b><button className="secondary-button" onClick={() => refetch()}>Retry</button></EmptyState> : <section className="service-grid">
      {rows.map((item) => <article className={`panel service-card ${item.status.toLowerCase()}`} key={item.serviceId}>
        <div className="service-card-head"><div><code>{item.serviceId}</code><h2>{item.name}</h2></div><StatusBadge value={item.status}/></div>
        <div className="service-stats"><div><span>CONSUMER LAG</span><b>{item.consumerLag ?? "—"}</b></div><div><span>DELIVERED</span><b>{item.delivered.toLocaleString()}</b></div><div><span>FAILED</span><b>{item.failed}</b></div><div><span>PENDING</span><b>{item.pending}</b></div></div>
        <div className="service-footer"><span>Last seen {new Date(item.lastSeen).toLocaleTimeString()}</span><button disabled={mutation.isPending||!canOperate} title={canOperate?"Change controlled service state":"VIEWER accounts are read-only"} onClick={() => toggle(item)}>{item.status === "ONLINE" ? <><WifiOff size={12}/>Simulate failure</> : <><RotateCw size={12}/>Restore service</>}</button></div>
      </article>)}
    </section>}
  </>;
}
