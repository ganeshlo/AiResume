// ─── Axios base client with auth + refresh interceptors ──────
import axios from 'axios';
import { getAccessToken, getRefreshToken, setTokens, clearTokens } from '@utils/tokenStorage';

const API_URL = import.meta.env.VITE_API_URL || '';
const API_VERSION = import.meta.env.VITE_API_VERSION || 'v1';

const client = axios.create({
  baseURL: `${API_URL}/api/${API_VERSION}`,
  timeout: 30_000,
  headers: { 'Content-Type': 'application/json' },
});

// ─── Request: inject Bearer ─────────────────────────────────
client.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// ─── Response: refresh on 401 once ──────────────────────────
let isRefreshing = false;
let queue = [];

const processQueue = (error, token = null) => {
  queue.forEach((p) => (error ? p.reject(error) : p.resolve(token)));
  queue = [];
};

client.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status !== 401 || original._retry) {
      return Promise.reject(error);
    }

    if (isRefreshing) {
      return new Promise((resolve, reject) => queue.push({ resolve, reject })).then((token) => {
        original.headers.Authorization = `Bearer ${token}`;
        return client(original);
      });
    }

    original._retry = true;
    isRefreshing = true;

    try {
      const refresh = getRefreshToken();
      if (!refresh) throw new Error('No refresh token');
      const { data } = await axios.post(`${API_URL}/api/${API_VERSION}/auth/token/refresh/`, {
        refresh,
      });
      setTokens({ access: data.access, refresh: data.refresh || refresh });
      processQueue(null, data.access);
      original.headers.Authorization = `Bearer ${data.access}`;
      return client(original);
    } catch (err) {
      processQueue(err, null);
      clearTokens();
      window.location.href = '/login';
      return Promise.reject(err);
    } finally {
      isRefreshing = false;
    }
  },
);

export default client;
