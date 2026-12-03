import { useEffect, useSyncExternalStore, type ReactNode } from "react";
import { apiClient } from "../apiClient";
import { AuthContext, AuthRequestError, type AuthContextValue } from "./useAuth";
import { tokenStore } from "./tokenStore";

export function AuthProvider({ children }: { children: ReactNode }) {
  const state = useSyncExternalStore(tokenStore.subscribe, tokenStore.getState, tokenStore.getState);

  useEffect(() => {
    void tokenStore.initialize();
  }, []);

  const value: AuthContextValue = {
    user: state.user,
    accessToken: state.accessToken,
    initializing: state.initializing,
    isAuthenticated: state.accessToken !== null,
    async login(email, password, mfaCode) {
      const { data, error } = await apiClient.POST("/auth/login", {
        body: { email, password, ...(mfaCode ? { mfa_code: mfaCode } : {}) },
      });
      if (error) throw new AuthRequestError(error);
      tokenStore.applyTokenPair(data);
      return data.user;
    },
    async register(name, email, password) {
      const { data, error } = await apiClient.POST("/auth/register", { body: { name, email, password } });
      if (error) throw new AuthRequestError(error);
      tokenStore.applyTokenPair(data);
      return data.user;
    },
    async logout() {
      const refreshToken = tokenStore.getRefreshToken();
      if (refreshToken) {
        // Best-effort - a failed/offline revoke shouldn't block the client
        // from forgetting the session locally.
        await apiClient.POST("/auth/logout", { body: { refresh_token: refreshToken } }).catch(() => undefined);
      }
      tokenStore.clearSession();
    },
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
