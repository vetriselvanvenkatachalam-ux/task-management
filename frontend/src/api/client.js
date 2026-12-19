import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000",
  timeout: 10000,
  withCredentials: true,
  headers: { "Content-Type": "application/json" },
});

function csrfCookie() {
  const prefix = "taskflow_csrf=";
  const entry = document.cookie.split("; ").find(item => item.startsWith(prefix));
  return entry ? decodeURIComponent(entry.slice(prefix.length)) : null;
}

api.interceptors.request.use((config) => {
  const method = (config.method || "get").toLowerCase();
  if (!["get", "head", "options"].includes(method)) {
    const csrf = csrfCookie();
    if (csrf) config.headers["X-CSRF-Token"] = csrf;
  }
  return config;
});


let refreshPromise = null;
api.interceptors.response.use(
  response => response,
  async error => {
    const original = error.config;
    const url = original?.url || "";
    const isAuthEndpoint = ["/api/v1/auth/login", "/api/v1/auth/register", "/api/v1/auth/refresh", "/api/v1/auth/logout"].some(path => url.includes(path));
    if (error.response?.status !== 401 || !original || original._retried || isAuthEndpoint) {
      return Promise.reject(error);
    }
    original._retried = true;
    try {
      if (!refreshPromise) refreshPromise = api.post("/api/v1/auth/refresh").finally(() => { refreshPromise = null; });
      await refreshPromise;
      return api(original);
    } catch (refreshError) {
      window.dispatchEvent(new Event("taskflow:unauthorized"));
      return Promise.reject(refreshError);
    }
  },
);
