import type { ReactNode } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";

import { useAuth, HOME_BY_ROLE } from "../auth";
import { Logo } from "./Logo";
import { ThemeToggle } from "./ThemeToggle";

const LINKS = [
  { to: "/sobre", label: "Sobre nós" },
  { to: "/faq", label: "Perguntas frequentes" },
];

/** Moldura das páginas abertas (acesso, Sobre nós, FAQ). */
export function PublicLayout({ children }: { children: ReactNode }) {
  const { me } = useAuth();
  const onAccessPage = ["/login", "/cadastro"].includes(useLocation().pathname);
  return (
    <div className="paper page-glow flex min-h-screen flex-col bg-canvas">
      <a
        href="#conteudo"
        className="sr-only z-50 rounded-lg bg-surface px-3 py-2 text-sm font-semibold text-primary-ink focus:not-sr-only focus:fixed focus:left-4 focus:top-3"
      >
        Pular para o conteúdo
      </a>
      <header className="brand-rule border-b border-line/60 bg-canvas/70 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
          <Link to="/login" className="shrink-0 rounded-lg" aria-label="Marco, ir para o acesso">
            <Logo className="h-7" />
          </Link>
          <nav aria-label="Principal" className="flex items-center gap-1 self-stretch text-sm font-medium">
            {LINKS.map((l) => (
              <NavLink
                key={l.to}
                to={l.to}
                className={({ isActive }) =>
                  `relative hidden h-16 items-center px-3 transition sm:flex ${
                    isActive
                      ? "m-indicator text-ink after:absolute after:inset-x-3 after:bottom-0 after:h-0.5 after:rounded-full after:bg-accent"
                      : "text-ink-muted hover:text-ink"
                  }`
                }
              >
                {l.label}
              </NavLink>
            ))}
            <ThemeToggle />
            {!onAccessPage && (
            <Link
              to={me ? HOME_BY_ROLE[me.user.role] : "/login"}
              className="ml-1 rounded-xl bg-primary px-4 py-2 font-semibold text-white transition hover:bg-primary-hover active:scale-[0.98]"
            >
              {me ? "Abrir meu painel" : "Entrar"}
            </Link>
            )}
          </nav>
        </div>
        <nav aria-label="Páginas" className="flex gap-1 border-t border-line px-2 text-sm font-medium sm:hidden">
          {LINKS.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              className={({ isActive }) =>
                `relative flex-1 px-2 py-2.5 text-center ${
                  isActive ? "m-indicator text-ink after:absolute after:inset-x-8 after:bottom-0 after:h-0.5 after:rounded-full after:bg-accent" : "text-ink-muted"
                }`
              }
            >
              {l.label}
            </NavLink>
          ))}
        </nav>
      </header>
      <main id="conteudo" className="flex-1">
        {children}
      </main>
      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-6 text-sm text-ink-muted sm:px-6">
          <span>
            © {new Date().getFullYear()} Marco
            <span aria-hidden className="mx-1.5 text-line">·</span>
            Desenvolvido por <span className="font-medium text-ink">Coffeebreakers</span>
          </span>
          <span className="flex gap-4">
            <Link to="/sobre" className="hover:text-ink">
              Sobre nós
            </Link>
            <Link to="/faq" className="hover:text-ink">
              Perguntas frequentes
            </Link>
          </span>
        </div>
      </footer>
    </div>
  );
}
