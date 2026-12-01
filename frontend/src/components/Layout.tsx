import type { ReactNode } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";

import { HOME_BY_ROLE, useAuth } from "../auth";
import { AccountMenu } from "./AccountMenu";
import { Logo } from "./Logo";
import { ThemeToggle } from "./ThemeToggle";

export interface NavItem {
  to: string;
  label: string;
  icon: ReactNode;
  end?: boolean;
  /** Contador ao lado do rótulo (ex.: tarefas pendentes). Some quando é 0. */
  badge?: number;
}

/** Bolinha laranja com o número de pendências; o texto lido diz o que é. */
function NavBadge({ count, label }: { count?: number; label: string }) {
  if (!count) return null;
  return (
    <span className="grid h-[18px] min-w-[18px] place-items-center rounded-full bg-accent px-1 text-[0.6875rem] font-bold leading-none tabular-nums text-accent-on">
      <span aria-hidden>{count > 9 ? "9+" : count}</span>
      <span className="sr-only">
        {count} {count === 1 ? `${label.toLowerCase()} pendente` : `${label.toLowerCase()} pendentes`}
      </span>
    </span>
  );
}

/**
 * Moldura das áreas logadas. Com `nav`, a navegação fica no topo a partir de 768px e numa
 * barra inferior no celular. `wide` abre espaço para telas de gestão (tabelas, duas colunas).
 */
export function Shell({
  nav,
  wide,
  glow,
  status,
  children,
}: {
  nav?: NavItem[];
  wide?: boolean;
  /** Brilho cobalto/laranja no topo (área do aluno). */
  glow?: boolean;
  /** Peça curta no cabeçalho, antes do tema e da conta (ex.: Chispas do aluno). */
  status?: ReactNode;
  children?: ReactNode;
}) {
  const { me } = useAuth();
  const { pathname } = useLocation();
  const width = wide ? "max-w-6xl" : "max-w-3xl";
  return (
    <div className={`paper min-h-screen bg-canvas ${glow ? "page-glow" : ""}`}>
      <a
        href="#conteudo"
        className="sr-only z-50 rounded-lg bg-surface px-3 py-2 text-sm font-semibold text-primary-ink focus:not-sr-only focus:fixed focus:left-4 focus:top-3"
      >
        Pular para o conteúdo
      </a>
      <header className="brand-rule sticky top-0 z-20 border-b border-line/60 bg-surface/90 backdrop-blur">
        <div className={`mx-auto flex h-16 items-center justify-between gap-3 px-4 sm:px-6 ${width}`}>
          <div className="flex min-w-0 items-center gap-4">
            <Link to={me ? HOME_BY_ROLE[me.user.role] : "/"} className="shrink-0 rounded-lg" aria-label="Marco, página inicial">
              <Logo className="h-6 sm:h-7" />
            </Link>
            {nav && (
              <nav aria-label="Seções" className="hidden items-stretch md:flex">
                {nav.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.end}
                    className={({ isActive }) =>
                      `relative flex h-16 items-center gap-1.5 px-3 text-sm font-medium transition ${
                        isActive
                          ? "m-indicator text-ink after:absolute after:inset-x-3 after:bottom-0 after:h-0.5 after:rounded-full after:bg-accent"
                          : "text-ink-muted hover:text-ink"
                      }`
                    }
                  >
                    {item.label}
                    <NavBadge count={item.badge} label={item.label} />
                  </NavLink>
                ))}
              </nav>
            )}
          </div>
          <div className="flex shrink-0 items-center gap-1">
            {status}
            <ThemeToggle />
            <AccountMenu />
          </div>
        </div>
      </header>
      <main id="conteudo" className={`mx-auto px-4 py-6 sm:px-6 ${width} ${nav ? "pb-28 md:pb-10" : "pb-10"}`}>
        {/* A chave reinicia a animação de entrada a cada troca de tela. */}
        <div key={pathname} className="m-page">
          {children ?? <Outlet />}
        </div>
      </main>
      {nav && (
        <nav
          aria-label="Seções"
          className="fixed inset-x-0 bottom-0 z-20 border-t border-line bg-surface pb-[env(safe-area-inset-bottom)] md:hidden"
        >
          <div className="mx-auto flex max-w-2xl">
            {nav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `relative flex min-h-[56px] flex-1 flex-col items-center justify-center gap-0.5 text-[0.6875rem] font-medium transition ${
                    isActive
                      ? "m-indicator text-ink before:absolute before:top-0 before:h-0.5 before:w-8 before:rounded-full before:bg-accent"
                      : "text-ink-muted"
                  }`
                }
              >
                <span className="relative">
                  {item.icon}
                  {item.badge ? (
                    <span className="absolute -right-2.5 -top-1.5">
                      <NavBadge count={item.badge} label={item.label} />
                    </span>
                  ) : null}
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
