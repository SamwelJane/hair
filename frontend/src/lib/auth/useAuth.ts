import { createContext, useContext } from "react";
import type { components } from "@hiar-business/api-client";
import type { tokenStore } from "./tokenStore";

export type UserOut = components["schemas"]["UserOut"];

export interface AuthContextValue {
  user: ReturnType<typeof tokenStore.getState>["user"];
  accessToken: string | null;
  initializing: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string, mfaCode?: string) => Promise<UserOut>;
  register: (name: string, email: string, password: string) => Promise<UserOut>;
  logout: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export class AuthRequestError extends Error {
  detail: unknown;

  constructor(detail: unknown) {
    super(
      typeof detail === "object" && detail && "detail" in detail
        ? String((detail as { detail: unknown }).detail)
        : "Request failed",
    );
    this.detail = detail;
  }
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
