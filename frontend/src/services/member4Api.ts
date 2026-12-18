const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
export async function api<T>(path: string, token: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}`, ...(init.headers ?? {}) },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed (${response.status})`);
  }
  return response.json();
}
export const member4Api = {
  overview: (token: string) => api<any>("/analytics/overview", token),
  gigPerformance: (token: string) => api<any>("/analytics/gig-performance", token),
  sourcingPerformance: (token: string) => api<any>("/analytics/sourcing-performance", token),
  revenue: (token: string) => api<any>("/analytics/revenue", token),
  notifications: (token: string) => api<any[]>("/comms/notifications", token),
  invoices: (token: string) => api<any[]>("/billing/invoices", token),
  gigs: (token: string) => api<any[]>("/gig/requests", token),
  plans: (token: string) => api<any[]>("/billing/plans", token),
};
export const operationsApi = {
  createGig: (token: string, body: unknown) => api<any>("/gig/requests", token, { method: "POST", body: JSON.stringify(body) }),
  applyGig: (token: string, id: number, body: unknown) => api<any>(`/gig/requests/${id}/apply`, token, { method: "POST", body: JSON.stringify(body) }),
  registerConsultant: (token: string, body: unknown) => api<any>("/sourcing/consultants/me", token, { method: "POST", body: JSON.stringify(body) }),
  sourcingRequests: (token: string) => api<any[]>("/sourcing/requests", token),
  checkout: (token: string, body: unknown) => api<any>("/billing/checkout", token, { method: "POST", body: JSON.stringify(body) }),
  devices: (token: string) => api<any[]>("/licensing/devices/me", token),
  revokeDevice: (token: string, id: number) => api<any>(`/licensing/devices/${id}`, token, { method: "DELETE" }),
  allocateSeat: (token: string, body: unknown) => api<any>("/licensing/seats", token, { method: "POST", body: JSON.stringify(body) }),
  releaseSeat: (token: string, id: number) => api<any>(`/licensing/seats/${id}`, token, { method: "DELETE" }),
  registerDevice: (token: string, body: unknown) => api<any>("/licensing/devices/register", token, { method: "POST", body: JSON.stringify(body) }),
  markNotificationRead: (token: string, id: number) => api<any>(`/comms/notifications/${id}/read`, token, { method: "PATCH" }),
  recruitmentFunnel: (token: string) => api<any>("/analytics/recruitment-funnel", token),
};

export const workerApi = {
  saveProfile: (token: string, body: unknown) => api<any>("/gig/workers/me", token, { method: "POST", body: JSON.stringify(body) }),
  addAvailability: (token: string, body: unknown) => api<any>("/gig/workers/me/availability", token, { method: "POST", body: JSON.stringify(body) }),
  applyGig: (token: string, id: number, body: unknown) => api<any>(`/gig/requests/${id}/apply`, token, { method: "POST", body: JSON.stringify(body) }),
  invitations: (token: string) => api<any[]>("/sourcing/consultants/me/invitations", token),
  acceptInvitation: (token: string, requestId: number, invitationId: number) => api<any>(`/sourcing/requests/${requestId}/invitations/${invitationId}/accept`, token, { method: "POST" }),
  submitCandidate: (token: string, requestId: number, body: unknown) => api<any>(`/sourcing/requests/${requestId}/submissions`, token, { method: "POST", body: JSON.stringify(body) }),
};
export const communityApi = {
  posts: (token: string) => api<any[]>("/comms/community/posts", token),
  createPost: (token: string, body: unknown) => api<any>("/comms/community/posts", token, { method: "POST", body: JSON.stringify(body) }),
  faqs: (token: string) => api<any[]>("/comms/faqs", token),
  createTicket: (token: string, body: unknown) => api<any>("/comms/support/tickets", token, { method: "POST", body: JSON.stringify(body) }),
  myTickets: (token: string) => api<any[]>("/comms/support/tickets/me", token),
  preferences: (token: string) => api<any[]>("/comms/preferences", token),
  savePreference: (token: string, body: unknown) => api<any>("/comms/preferences", token, { method: "PUT", body: JSON.stringify(body) }),
};
