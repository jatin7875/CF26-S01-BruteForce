const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";
const TIMEOUT_MS = 10_000;

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, { ...init, signal: controller.signal, headers: { "Content-Type": "application/json", ...init.headers } });
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: response.statusText })) as { detail?: string };
      throw new ApiError(response.status, typeof error.detail === "string" ? error.detail : "CityPulse API request failed");
    }
    if (response.status === 204) return undefined as T;
    return response.json() as Promise<T>;
  } finally { window.clearTimeout(timeout); }
}

export const http = {
  get: <T>(path:string) => request<T>(path, {}),
  post: <T>(path:string, body:unknown) => request<T>(path, { method:"POST", body:JSON.stringify(body) }),
  patch: <T>(path:string, body:unknown) => request<T>(path, { method:"PATCH", body:JSON.stringify(body) }),
};
