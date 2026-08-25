import type { CityPulseMessage, SocketStatus } from "../types";

type MessageListener = (message: CityPulseMessage) => void;
type StatusListener = (status: SocketStatus) => void;

function websocketUrl(): string {
  if (import.meta.env.VITE_WS_URL) return import.meta.env.VITE_WS_URL;
  const apiUrl = new URL(import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api");
  apiUrl.protocol = apiUrl.protocol === "https:" ? "wss:" : "ws:";
  apiUrl.pathname = "/ws/events";
  return apiUrl.toString();
}

class CityPulseSocket {
  private socket: WebSocket | null = null;
  private messageListeners = new Set<MessageListener>();
  private statusListeners = new Set<StatusListener>();
  private retryTimer: number | undefined;
  private retryCount = 0;
  private intentionallyClosed = false;
  private currentStatus: SocketStatus = "OFFLINE";

  subscribeMessages(listener: MessageListener): () => void {
    this.messageListeners.add(listener);
    return () => this.messageListeners.delete(listener);
  }

  subscribeStatus(listener: StatusListener): () => void {
    this.statusListeners.add(listener);
    listener(this.currentStatus);
    return () => this.statusListeners.delete(listener);
  }

  connect(): void {
    if (typeof window === "undefined" || this.socket?.readyState === WebSocket.OPEN || this.socket?.readyState === WebSocket.CONNECTING) return;
    this.intentionallyClosed = false;
    this.setStatus(this.retryCount ? "RECONNECTING" : "CONNECTING");
    const socket = new WebSocket(websocketUrl());
    this.socket = socket;
    socket.onopen = () => {
      this.retryCount = 0;
      this.setStatus("CONNECTED");
    };
    socket.onmessage = (event) => {
      try {
        const parsed = JSON.parse(String(event.data)) as CityPulseMessage;
        if (parsed && typeof parsed.type === "string") {
          this.messageListeners.forEach((listener) => listener(parsed));
        }
      } catch {
        // Ignore malformed frames; the connection remains usable for later events.
      }
    };
    socket.onerror = () => socket.close();
    socket.onclose = () => {
      if (this.socket === socket) this.socket = null;
      if (this.intentionallyClosed) {
        this.setStatus("OFFLINE");
        return;
      }
      this.retryCount += 1;
      this.setStatus("RECONNECTING");
      const delay = Math.min(15_000, 1_000 * 2 ** Math.min(this.retryCount - 1, 4));
      window.clearTimeout(this.retryTimer);
      this.retryTimer = window.setTimeout(() => this.connect(), delay);
    };
  }

  disconnect(): void {
    this.intentionallyClosed = true;
    window.clearTimeout(this.retryTimer);
    this.socket?.close();
    this.socket = null;
    this.setStatus("OFFLINE");
  }

  private setStatus(status: SocketStatus): void {
    this.currentStatus = status;
    this.statusListeners.forEach((listener) => listener(status));
  }
}

export const cityPulseSocket = new CityPulseSocket();
