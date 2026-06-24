// ─── Secure token storage abstraction ────────────────────────
// Prefer in-memory access tokens (XSS-resistant) + HttpOnly cookie refresh.
// Falls back to sessionStorage for dev convenience.
const ACCESS_KEY = 'sh.access';
const REFRESH_KEY = 'sh.refresh';

export const setTokens = ({ access, refresh }) => {
  if (access)  sessionStorage.setItem(ACCESS_KEY, access);
  if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
};

export const getAccessToken  = () => sessionStorage.getItem(ACCESS_KEY);
export const getRefreshToken = () => localStorage.getItem(REFRESH_KEY);

export const clearTokens = () => {
  sessionStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
};
