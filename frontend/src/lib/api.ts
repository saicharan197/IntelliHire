import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";

const API_BASE = "/api/v1";

const ACCESS_KEY = "intellihire_access_token";
const REFRESH_KEY = "intellihire_refresh_token";

export const tokenStorage = {
  getAccess: () => localStorage.getItem(ACCESS_KEY),
  getRefresh: () => localStorage.getItem(REFRESH_KEY),
  setTokens: (access: string, refresh: string) => {
    localStorage.setItem(ACCESS_KEY, access);
    localStorage.setItem(REFRESH_KEY, refresh);
  },
  setAccess: (access: string) => localStorage.setItem(ACCESS_KEY, access),
  clear: () => {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};

interface RetriableRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

export const apiClient = axios.create({
  baseURL: API_BASE,
  headers: { Accept: "application/json" },
});

let refreshRequest: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  const refresh = tokenStorage.getRefresh();
  if (!refresh) return null;

  try {
    const { data } = await axios.post<{ access_token: string }>(
      `${API_BASE}/auth/refresh`,
      { refresh_token: refresh },
      { headers: { "Content-Type": "application/json" } },
    );
    tokenStorage.setAccess(data.access_token);
    return data.access_token;
  } catch {
    tokenStorage.clear();
    window.dispatchEvent(new Event("auth:expired"));
    return null;
  }
}

apiClient.interceptors.request.use((config) => {
  const token = tokenStorage.getAccess();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const request = error.config as RetriableRequestConfig | undefined;
    const isRefreshRequest = request?.url?.includes("/auth/refresh") ?? false;
    if (error.response?.status === 401 && request && !request._retry && !isRefreshRequest) {
      request._retry = true;
      refreshRequest ??= refreshAccessToken().finally(() => {
        refreshRequest = null;
      });
      const newToken = await refreshRequest;
      if (newToken) {
        request.headers.Authorization = `Bearer ${newToken}`;
        return apiClient(request);
      }
    }
    return Promise.reject(error);
  },
);

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail.map((item) => item?.msg || JSON.stringify(item)).join("; ");
    }
    if (detail) return JSON.stringify(detail);
    return error.message || "The request could not be completed.";
  }
  return error instanceof Error ? error.message : "The request could not be completed.";
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }

  let data: unknown = options.body;
  if (typeof data === "string" && headers.get("Content-Type")?.includes("application/json")) {
    try {
      data = JSON.parse(data);
    } catch {
      // Preserve non-JSON request bodies as sent by the caller.
    }
  }

  try {
    const response = await apiClient.request<T>({
      url: path,
      method: options.method || "GET",
      headers: Object.fromEntries(headers.entries()),
      data,
      signal: options.signal || undefined,
    });
    return response.data;
  } catch (error) {
    throw new Error(getApiErrorMessage(error));
  }
}
