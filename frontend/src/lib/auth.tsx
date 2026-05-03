import React, { createContext, useContext, useMemo, useState } from "react";

import { api } from "./api";

type AuthContextValue = {
  token: string | null;
  role: string | null;
  isAuthed: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(
    () => localStorage.getItem("access_token") || null,
  );
  const [role, setRole] = useState<string | null>(() => localStorage.getItem("user_role") || null);

  async function login(email: string, password: string) {
    const res = await api.post("/auth/login", { email, password });
    const t = res.data.access_token as string;
    const r = (res.data.role as string) || null;
    localStorage.setItem("access_token", t);
    if (r) localStorage.setItem("user_role", r);
    setToken(t);
    setRole(r);
  }

  async function register(email: string, password: string) {
    await api.post("/auth/register", { email, password });
    await login(email, password);
  }

  function logout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_role");
    setToken(null);
    setRole(null);
  }

  const value = useMemo<AuthContextValue>(
    () => ({
      token,
      role,
      isAuthed: Boolean(token),
      login,
      register,
      logout,
    }),
    [token, role],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
