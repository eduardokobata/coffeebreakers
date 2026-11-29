import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

import { api, getToken, setToken } from "./api";
import type { Me } from "./types";

interface AuthValue {
  me: Me | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<Me>;
  logout: () => void;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    if (!getToken()) {
      setMe(null);
      setLoading(false);
      return;
    }
    try {
      setMe(await api<Me>("/api/auth/me"));
    } catch {
      setToken(null);
      setMe(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    const onLogout = () => {
      setToken(null);
      setMe(null);
    };
    window.addEventListener("trilha:logout", onLogout);
    return () => window.removeEventListener("trilha:logout", onLogout);
  }, [refresh]);

  const login = async (email: string, password: string) => {
    const res = await api<{ token: string }>("/api/auth/login", { method: "POST", body: { email, password } });
    setToken(res.token);
    const data = await api<Me>("/api/auth/me");
    setMe(data);
    return data;
  };

  const logout = () => {
    api("/api/auth/logout", { method: "POST" }).catch(() => undefined);
    setToken(null);
    setMe(null);
  };

  return <AuthContext.Provider value={{ me, loading, login, logout, refresh }}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth fora do AuthProvider");
  return ctx;
}

export const HOME_BY_ROLE: Record<string, string> = {
  aluno: "/aluno",
  responsavel: "/responsavel",
  professor: "/professor",
  admin_escola: "/admin",
  revisor: "/revisor",
};
