
import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "https://tracewise-ai-backend.onrender.com",
  timeout: 120000,
});

export const getServices = () => api.get("/services/");
export const getIncidents = () => api.get("/incidents/");
export const getAnomalies = (serviceId) =>
  api.get("/anomalies/", { params: { service_id: serviceId } });

export const getMonitoringHealth = () =>
  api.get("/monitoring/health");

export const getMetrics = () => api.get("/metrics/");
export const getDependencies = () => api.get("/dependencies/");

export const getRootCause = (serviceId, traceId) =>
  api.get(`/root-cause/${serviceId}`, {
    params: traceId ? { trace_id: traceId } : {},
  });

export const getAIHistory = (serviceId) =>
  api.get(`/ai-history/${serviceId}`);

export const getInvestigation = (serviceId, traceId) =>
  api.get(`/root-cause/${serviceId}/investigation`, {
    params: traceId ? { trace_id: traceId } : {},
    timeout: 200000,
  });

export default api;
