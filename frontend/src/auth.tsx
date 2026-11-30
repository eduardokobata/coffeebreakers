import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

import { api, getToken, setToken } from "./api";
import type { Me, Role } from "./types";

export interface SignupData {
  role: "aluno" | "responsavel";
  name: string;
  email: string;
  password: string;
  birth_date: string;
  grade?: number;
  guardian_email?: string;
}

interface AuthValue {
  me: Me | null;
  loading: boolean;
  login: (email: string, password: string, role?: Role) => Promise<Me>;
  signup: (data: SignupData) => Promise<Me>;
  quickLogin: (email: string) => Promise<Me>;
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

  /** Guarda o token e carrega o perfil; se o perfil falhar, não deixa uma sessão pela metade. */
  const startSession = async (token: string) => {
    setToken(token);
    try {
      const data = await api<Me>("/api/auth/me");
      setMe(data);
      return data;
    } catch (err) {
      setToken(null);
      setMe(null);
      throw err;
    }
  };

  /** O cargo escolhido na tela vai junto: o backend recusa se a conta for de outro cargo. */
  const login = async (email: string, password: string, role?: Role) => {
    const res = await api<{ token: string }>("/api/auth/login", {
      method: "POST",
      body: { email: email.trim().toLowerCase(), password, role },
    });
    return startSession(res.token);
  };

  /** Acesso rápido às contas de teste: a senha nunca passa pelo navegador. */
  const quickLogin = async (email: string) => {
    const res = await api<{ token: string }>("/api/auth/acesso-rapido", { method: "POST", body: { email } });
    return startSession(res.token);
  };

  const signup = async (data: SignupData) => {
    const res = await api<{ token: string }>("/api/auth/cadastro", {
      method: "POST",
      body: {
        ...data,
        name: data.name.trim(),
        email: data.email.trim().toLowerCase(),
        guardian_email: data.guardian_email?.trim().toLowerCase(),
      },
    });
    return startSession(res.token);
  };

  const logout = () => {
    api("/api/auth/logout", { method: "POST" }).catch(() => undefined);
    setToken(null);
    setMe(null);
  };

  return <AuthContext.Provider value={{ me, loading, login, signup, quickLogin, logout, refresh }}>{children}</AuthContext.Provider>;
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
  admin_escola: "/escola",
};

/**
 * Destino após entrar: volta à página protegida que levou ao login, se ela for da área
 * do próprio papel; senão, vai para a página inicial do papel. Só caminhos internos.
 */
export function homeAfterLogin(role: string, from?: string | null): string {
  const home = HOME_BY_ROLE[role] ?? "/";
  if (from && from.startsWith("/") && !from.startsWith("//") && (from === home || from.startsWith(`${home}/`))) {
    return from;
  }
  return home;
}
