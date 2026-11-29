import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";

import { ApiError } from "../api";
import { HOME_BY_ROLE, useAuth } from "../auth";
import { Button, Card, ErrorBox } from "../components/ui";
import { useApi } from "../hooks";
import type { DemoAccount, Role } from "../types";

const ROLE_ORDER: { role: Role; title: string }[] = [
  { role: "aluno", title: "Alunos" },
  { role: "responsavel", title: "Responsáveis" },
  { role: "professor", title: "Professores" },
  { role: "admin_escola", title: "Administração da escola" },
  { role: "revisor", title: "Equipe de revisão" },
];

export default function Login() {
  const { me, login } = useAuth();
  const navigate = useNavigate();
  const demo = useApi<DemoAccount[]>("/api/auth/contas-demo");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (me) return <Navigate to={HOME_BY_ROLE[me.user.role]} replace />;

  const doLogin = async (e: string, p: string) => {
    setBusy(true);
    setError(null);
    try {
      const data = await login(e, p);
      navigate(HOME_BY_ROLE[data.user.role]);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Não foi possível entrar.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-blue-50 to-slate-50 px-4 py-10">
      <div className="mx-auto max-w-md space-y-6">
        <div className="text-center">
          <h1 className="text-3xl font-bold text-[#1c5cab]">Trilha BNCC</h1>
          <p className="mt-1 text-slate-600">Estudo adaptativo de Matemática e Língua Portuguesa · EF II</p>
        </div>
        <Card>
          <form
            className="space-y-3"
            onSubmit={(e) => {
              e.preventDefault();
              doLogin(email, password);
            }}
          >
            <input
              className="w-full rounded-xl border border-slate-300 px-3 py-2.5"
              placeholder="E-mail"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
            <input
              className="w-full rounded-xl border border-slate-300 px-3 py-2.5"
              placeholder="Senha"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            {error && <ErrorBox message={error} />}
            <Button type="submit" disabled={busy || !email || !password} className="w-full">
              Entrar
            </Button>
          </form>
        </Card>

        <Card>
          <h2 className="font-semibold text-slate-900">Contas de demonstração</h2>
          <p className="mb-3 text-xs text-slate-500">Dados 100% sintéticos. Toque para entrar (senha demo123).</p>
          <div className="space-y-4">
            {ROLE_ORDER.map(({ role, title }) => {
              const accounts = demo.data?.filter((a) => a.role === role) ?? [];
              if (!accounts.length) return null;
              return (
                <div key={role}>
                  <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">{title}</h3>
                  <ul className="space-y-1.5">
                    {accounts.map((a) => (
                      <li key={a.email}>
                        <button
                          disabled={busy}
                          onClick={() => doLogin(a.email, a.password)}
                          className="w-full rounded-xl border border-slate-200 px-3 py-2 text-left hover:border-[#2a78d6] hover:bg-blue-50"
                        >
                          <div className="text-sm font-medium text-slate-900">{a.name}</div>
                          <div className="text-xs text-slate-500">{a.note}</div>
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              );
            })}
          </div>
        </Card>
      </div>
    </div>
  );
}
