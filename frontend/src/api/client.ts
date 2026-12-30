import axios from "axios";

export const ACCESS_TOKEN_KEY = "tms_access_token";
export const REFRESH_TOKEN_KEY = "tms_refresh_token";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "/api/v1").replace(/\/+$/, "");

export const client = axios.create({ baseURL: API_BASE_URL });

client.interceptors.request.use((config) => {
  const token = localStorage.getItem(ACCESS_TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// --- single-flight refresh ---
let refreshPromise: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = localStorage.getItem(REFRESH_TOKEN_KEY);
  if (!refreshToken) return null;
  try {
    const resp = await axios.post(`${API_BASE_URL}/auth/refresh`, {
      refresh_token: refreshToken,
    });
    const accessToken: string = resp.data.access_token;
    localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
    return accessToken;
  } catch {
    return null;
  }
}

// --- retry transient GET failures (network blips, 502/503/504) ---
const RETRY_STATUSES = new Set([502, 503, 504]);
const MAX_RETRIES = 2;
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

function shouldRetry(error: unknown): boolean {
  if (!axios.isAxiosError(error)) return false;
  const config = error.config;
  if (!config || config.method !== "get") return false;
  const attempts = (config as { _retries?: number })._retries ?? 0;
  if (attempts >= MAX_RETRIES) return false;
  // network error without response, or transient gateway errors
  if (!error.response) return true;
  return RETRY_STATUSES.has(error.response.status);
}

client.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;

    // retry transient GET failures with exponential backoff
    if (original && shouldRetry(error)) {
      original._retries = ((original as { _retries?: number })._retries ?? 0) + 1;
      await sleep(500 * 2 ** (original._retries - 1));
      return client(original);
    }

    if (
      error.response?.status === 401 &&
      original &&
      !original._retry &&
      !original.url?.includes("/auth/")
    ) {
      original._retry = true;
      refreshPromise = refreshPromise ?? refreshAccessToken();
      const newToken = await refreshPromise;
      refreshPromise = null;
      if (newToken) {
        original.headers.Authorization = `Bearer ${newToken}`;
        return client(original);
      }
      localStorage.removeItem(ACCESS_TOKEN_KEY);
      localStorage.removeItem(REFRESH_TOKEN_KEY);
      window.dispatchEvent(new Event("tms-logout"));
    }
    return Promise.reject(error);
  },
);

export function apiError(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data;
    if (data?.errors?.length) {
      return data.errors.map((e: { field: string; message: string }) => `${e.field}: ${e.message}`).join(", ");
    }
    return data?.detail ?? err.message;
  }
  return "Something went wrong";
}