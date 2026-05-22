const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed with ${response.status}`);
  }
  return response.json();
}

export const api = {
  chat: (payload) => request("/api/chat", { method: "POST", body: JSON.stringify(payload) }),
  conversations: () => request("/api/conversations"),
  conversation: (id) => request(`/api/conversations/${id}`),
  cancelConversation: (id) => request(`/api/conversations/${id}/cancel`, { method: "POST" }),
  metricsSummary: () => request("/api/metrics/summary"),
  metricsTimeseries: () => request("/api/metrics/timeseries"),
  metricsModels: () => request("/api/metrics/models"),
};
