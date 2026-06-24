import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { jwtDecode } from 'jwt-decode';

import { authApi } from '@api/auth.api';
import { clearTokens, getAccessToken, setTokens } from '@utils/tokenStorage';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const hydrateFromToken = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      // SimpleJWT puts the PK under `user_id` (USER_ID_CLAIM in settings).
      const { user_id, email, role } = jwtDecode(token);
      setUser({ id: user_id, email, role });
      // Also fetch fresh profile from /auth/me/
      const { data } = await authApi.me();
      setUser({ ...data });
    } catch {
      clearTokens();
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    hydrateFromToken();
  }, [hydrateFromToken]);

  const login = useCallback(async (email, password) => {
    const { data } = await authApi.login({ email, password });
    setTokens({ access: data.access, refresh: data.refresh });
    const me = await authApi.me();
    setUser(me.data);
    return me.data;
  }, []);

  /**
   * Used by RegisterPage. POST /auth/register/ now returns
   * `{ user, access, refresh }`, so we can sign the user straight in
   * without bouncing back to /login.
   */
  const loginWithTokens = useCallback(({ access, refresh, user: u }) => {
    setTokens({ access, refresh });
    setUser(u);
    return u;
  }, []);

  const logout = useCallback(async () => {
    try {
      await authApi.logout(localStorage.getItem('sh.refresh'));
    } catch {
      /* ignore */
    } finally {
      clearTokens();
      setUser(null);
    }
  }, []);

  /** Re-fetch /auth/me/ and update context.  Used after onboarding completes
   *  so RoleRoute / RecruiterOnboardedRoute see the new `onboarded` flag. */
  const refreshUser = useCallback(async () => {
    const { data } = await authApi.me();
    setUser(data);
    return data;
  }, []);

  const value = useMemo(
    () => ({
      user, loading,
      login, loginWithTokens, logout, refreshUser,
      isAuthenticated: !!user,
    }),
    [user, loading, login, loginWithTokens, logout, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>');
  return ctx;
};
