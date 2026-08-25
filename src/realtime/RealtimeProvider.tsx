"use client";

import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { cityPulseSocket } from "../services/websocket";
import type { CityEvent, CityPulseMessage, RealtimeMetrics, ReplayEventData, SocketStatus } from "../types";

const RealtimeContext = createContext<{status:SocketStatus;replayEvent:ReplayEventData|null}>({ status:"OFFLINE", replayEvent:null });

function mergeEvent(current: CityEvent[] | undefined, event: CityEvent): CityEvent[] {
  return [event, ...(current ?? []).filter((item) => item.eventId !== event.eventId)]
    .sort((a, b) => Date.parse(b.receivedAt) - Date.parse(a.receivedAt))
    .slice(0, 500);
}

export function RealtimeProvider({children}:{children:React.ReactNode}) {
  const queryClient = useQueryClient();
  const [status, setStatus] = useState<SocketStatus>("OFFLINE");
  const [replayEvent, setReplayEvent] = useState<ReplayEventData|null>(null);
  useEffect(() => {
    const unsubscribeStatus = cityPulseSocket.subscribeStatus((nextStatus) => {
      setStatus(nextStatus);
      if (nextStatus === "CONNECTED") {
        queryClient.invalidateQueries({ queryKey:["health"] });
        queryClient.invalidateQueries({ queryKey:["dashboard"] });
      }
    });
    const unsubscribeMessages = cityPulseSocket.subscribeMessages((message:CityPulseMessage) => {
      if (message.type === "EVENT_PROCESSED") {
        queryClient.setQueryData<CityEvent[]>(["events"], (current) => mergeEvent(current, message.data.event));
        queryClient.setQueryData<CityEvent[]>(["liveEventMarkers"], (current) => mergeEvent(current, message.data.event).slice(0, 24));
      } else if (message.type === "METRICS_UPDATED") {
        queryClient.setQueryData<RealtimeMetrics>(["realtimeMetrics"], message.data);
        queryClient.setQueryData<Record<string, unknown>>(["dashboard"], (current) => current ? {
          ...current,
          totalEvents:message.data.totalEvents,
          eventsPerMinute:message.data.eventsLastMinute,
          eventsPerSecond:Number((message.data.eventsLastMinute / 60).toFixed(2)),
          connectedWebsocketClients:message.data.connectedClients,
        } : current);
      } else if (message.type === "INCIDENT_UPDATED") {
        queryClient.invalidateQueries({ queryKey:["incidents"] });
        queryClient.invalidateQueries({ queryKey:["incident", message.data.incident.incidentId] });
      } else if (message.type === "SERVICE_STATUS_UPDATED" || message.type === "DELIVERY_STATUS_UPDATED") {
        queryClient.invalidateQueries({ queryKey:["services"] });
        queryClient.invalidateQueries({ queryKey:["incidents"] });
      } else if (message.type === "DUPLICATE_DETECTED") {
        queryClient.invalidateQueries({ queryKey:["dashboard"] });
        queryClient.invalidateQueries({ queryKey:["metrics"] });
      } else if (message.type === "REPLAY_EVENT") {
        setReplayEvent(message.data);
      }
    });
    cityPulseSocket.connect();
    return () => {
      unsubscribeMessages();
      unsubscribeStatus();
      cityPulseSocket.disconnect();
    };
  }, [queryClient]);
  const value = useMemo(() => ({status,replayEvent}), [status,replayEvent]);
  return <RealtimeContext.Provider value={value}>{children}</RealtimeContext.Provider>;
}

export function useRealtime() {
  return useContext(RealtimeContext);
}
