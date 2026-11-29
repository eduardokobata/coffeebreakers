import type { ReactNode } from "react";
import { NavLink, Outlet } from "react-router-dom";

import { useAuth } from "../auth";

const ROLE_LABEL: Record<string, string> = {
  aluno: "Aluno",
  responsavel: "Responsável",
  professor: "Professor(a)",
  admin_escola: "Administração da escola",
  revisor: "Revisão de conteúdo",
};

export function Shell({ nav, children }: { nav?: { to: string; label: string; icon: string; end?: boolean }[]; children?: ReactNode }) {
  const { me, logout } = useAuth();
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 z-10 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-2xl items-center justify-between px-4 py-3">
          <div>
            <div className="text-lg font-bold text-[#1c5cab]">Trilha BNCC</div>
            {me && (
              <div className="text-xs text-slate-500">
                {me.user.name} · {ROLE_LABEL[me.user.role]}
              </div>
            )}
          </div>
          <button onClick={logout} className="rounded-lg px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-100">
            Sair
          </button>
        </div>
      </header>
      <main className={`mx-auto max-w-2xl px-4 py-5 ${nav ? "pb-24" : ""}`}>{children ?? <Outlet />}</main>
      {nav && (
        <nav className="fixed inset-x-0 bottom-0 z-10 border-t border-slate-200 bg-white pb-[env(safe-area-inset-bottom)]">
          <div className="mx-auto flex max-w-2xl">
            {nav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `flex flex-1 flex-col items-center gap-0.5 py-2 text-xs ${
                    isActive ? "font-semibold text-[#1c5cab]" : "text-slate-500"
                  }`
                }
              >
                <span className="text-lg" aria-hidden>
                  {item.icon}
                </span>
                {item.label}
              </NavLink>
            ))}
          </div>
        </nav>
      )}
    </div>
  );
}
