const API = "/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (!headers.has("X-Actor-Source")) headers.set("X-Actor-Source", "admin_web");
  if (init?.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const res = await fetch(`${API}${path}`, { ...init, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const message = data?.error?.message || `Request failed (${res.status})`;
    const err = new Error(message) as Error & { code?: string; status?: number };
    err.code = data?.error?.code;
    err.status = res.status;
    throw err;
  }
  return data as T;
}

export const api = {
  health: () => request<{ status: string; mongo: boolean; ai_configured: boolean }>("/health"),
  cars: (params?: Record<string, string>) => {
    const q = params ? `?${new URLSearchParams(params)}` : "";
    return request<{ cars: import("./types").Car[] }>(`/cars${q}`);
  },
  stats: (params?: Record<string, string>) => {
    const q = params ? `?${new URLSearchParams(params)}` : "";
    return request<import("./types").InventoryStats>(`/cars/stats${q}`);
  },
  car: (id: string) =>
    request<{ car: import("./types").Car; status_history: import("./types").StatusHistory[]; work_order: import("./types").WorkOrder | null }>(
      `/cars/${id}`,
    ),
  drivers: () => request<{ drivers: import("./types").Driver[] }>("/drivers"),
  detailers: () => request<{ detailers: import("./types").Detailer[] }>("/detailers"),
  createDetailer: (payload: { display_name: string; role: string }) =>
    request<{ detailer: import("./types").Detailer }>("/detailers", { method: "POST", body: JSON.stringify(payload) }),
  removeDetailer: (detailerId: string) => request(`/detailers/${detailerId}`, { method: "DELETE" }),
  workOrders: (params?: Record<string, string>) => {
    const q = params ? `?${new URLSearchParams(params)}` : "";
    return request<{ work_orders: import("./types").WorkOrder[] }>(`/work-orders${q}`);
  },
  workOrder: (id: string) => request<{ work_order: import("./types").WorkOrder }>(`/work-orders/${id}`),
  tickTask: (wo: string, task: string, completed: boolean) =>
    request<{ work_order: import("./types").WorkOrder }>(`/work-orders/${wo}/tasks/${task}`, {
      method: "PATCH",
      body: JSON.stringify({ completed }),
    }),
  completeWorkOrder: (id: string) => request(`/work-orders/${id}/complete`, { method: "POST" }),
  requestPhoto: (wo: string, taskId: string, prompt?: string) =>
    request(`/work-orders/${wo}/photo-requests`, {
      method: "POST",
      body: JSON.stringify({ prompt, requested_by: "admin", task_id: taskId }),
    }),
  addTask: (wo: string, title: string) =>
    request<{ work_order: import("./types").WorkOrder }>(`/work-orders/${wo}/tasks`, { method: "POST", body: JSON.stringify({ title }) }),
  removeTask: (wo: string, taskId: string) =>
    request<{ work_order: import("./types").WorkOrder }>(`/work-orders/${wo}/tasks/${taskId}`, { method: "DELETE" }),
  signOffCar: (wo: string, note?: string) =>
    request<{ work_order: import("./types").WorkOrder }>(`/work-orders/${wo}/sign-off`, { method: "POST", body: JSON.stringify({ note }) }),
  rejectCar: (wo: string, note: string) =>
    request<{ work_order: import("./types").WorkOrder }>(`/work-orders/${wo}/reject`, { method: "POST", body: JSON.stringify({ note }) }),
  simulateRandomPhoto: () => request("/photo-requests/simulate-random", { method: "POST" }),
  sendToDetailer: (carId: string, detailer_id: string, reason: string, tasks?: string[]) =>
    request(`/cars/${carId}/send-to-detailer`, { method: "POST", body: JSON.stringify({ detailer_id, reason, tasks }) }),
  assignDriver: (carId: string, driver_id: string) =>
    request(`/cars/${carId}/assign-driver`, { method: "POST", body: JSON.stringify({ driver_id }) }),
  returnCar: (carId: string) => request(`/cars/${carId}/return-car`, { method: "POST" }),
  financials: (period: string) => request<import("./types").MarginsSummary>(`/financials?period=${period}`),
  financialPeriods: () => request<import("./types").FinancialPeriods>("/financials/periods"),
  rentals: (params?: Record<string, string>) => {
    const q = params ? `?${new URLSearchParams(params)}` : "";
    return request<{ rentals: import("./types").Rental[]; count: number }>(`/rentals${q}`);
  },
  rental: (id: string) => request<{ rental: import("./types").Rental }>(`/rentals/${id}`),
  createRental: (payload: Record<string, unknown>) =>
    request<{ rental: import("./types").Rental }>("/rentals", { method: "POST", body: JSON.stringify(payload) }),
  logRentalEntry: (id: string, payload: Record<string, unknown>) =>
    request<{ rental: import("./types").Rental }>(`/rentals/${id}/entries`, { method: "POST", body: JSON.stringify(payload) }),
  deleteRentalEntry: (id: string, entryId: string) =>
    request<{ rental: import("./types").Rental }>(`/rentals/${id}/entries/${entryId}`, { method: "DELETE" }),
  updateRental: (id: string, payload: Record<string, unknown>) =>
    request<{ rental: import("./types").Rental }>(`/rentals/${id}/update`, { method: "POST", body: JSON.stringify(payload) }),
  carFinancials: (carId: string, period: string) => request<import("./types").FinancialRow>(`/financials/${carId}?period=${period}`),
  logCost: (payload: Record<string, unknown>) => request("/financials/costs", { method: "POST", body: JSON.stringify(payload) }),
  resetDemo: () => request("/demo/reset", { method: "POST" }),
  agentStatus: () => request<{ configured: boolean; model: string }>("/agent/status"),
  carDescription: (payload: Record<string, unknown>) =>
    request<{ description: string }>("/agent/car-description", { method: "POST", body: JSON.stringify(payload) }),
  chatSessions: () =>
    request<{ sessions: Array<{ session_id: string; title: string; updated_at?: string; message_count: number }> }>("/agent/sessions"),
  chatSession: (sessionId: string) =>
    request<{ session_id: string | null; messages: StoredChatMessage[] }>(`/agent/sessions/${sessionId}`),
  latestChatSession: () => request<{ session_id: string | null; messages: StoredChatMessage[] }>("/agent/sessions/latest"),
  resetChat: (sessionId: string) =>
    request("/agent/reset-chat", { method: "POST", body: JSON.stringify({ session_id: sessionId }) }),
};

export type StoredChatMessage = {
  role: "user" | "assistant";
  content?: string;
  action_pills?: Array<{ text?: string; ok?: boolean }>;
  photos?: import("./types").PhotoRequest[];
  steps?: import("./types").AgentStep[];
  windows?: import("./types").AgentWindow[];
  question?: import("./types").AgentQuestion | null;
};

export function photoUrl(imageRef: string | null | undefined) {
  if (!imageRef) return "";
  return `/uploads/${imageRef}`;
}

export async function streamChat(
  payload: Record<string, unknown>,
  onEvent: (event: string, data: Record<string, unknown>) => void,
) {
  const res = await fetch(`${API}/agent/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Actor-Source": "admin_web" },
    body: JSON.stringify(payload),
  });
  if (!res.body) throw new Error("No stream");
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() || "";
    for (const part of parts) {
      const lines = part.split("\n");
      let event = "message";
      let data = "";
      for (const line of lines) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        if (line.startsWith("data:")) data += line.slice(5).trim();
      }
      if (data) {
        try {
          onEvent(event, JSON.parse(data));
        } catch {
          onEvent(event, { raw: data });
        }
      }
    }
  }
}
