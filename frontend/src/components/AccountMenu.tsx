import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../auth";
import { IconChevron } from "./icons";
import { StudentAvatar } from "./Marco";

const ROLE_LABEL: Record<string, string> = {
  aluno: "Aluno",
  responsavel: "Responsável",
  professor: "Professor",
  admin_escola: "Equipe da escola",
};

function initials(name: string): string {
  const parts = name.trim().split(/\s+/);
  return ((parts[0]?.[0] ?? "") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}

/**
 * Menu da conta no cabeçalho: Configurações, Ajuda, Sobre nós e Sair.
 * Fecha com Esc, clique fora ou ao escolher um item; as setas percorrem os itens.
 */
export function AccountMenu() {
  const { me, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    const items = () => Array.from(root.current?.querySelectorAll<HTMLElement>('[role="menuitem"]') ?? []);
    items()[0]?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
        button.current?.focus();
      }
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        const list = items();
        const i = list.indexOf(document.activeElement as HTMLElement);
        list[(i + (e.key === "ArrowDown" ? 1 : list.length - 1)) % list.length]?.focus();
      }
    };
    const onClick = (e: MouseEvent) => {
      if (!root.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onClick);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onClick);
    };
  }, [open]);

  if (!me) return null;
  const item =
    "flex w-full items-center rounded-lg px-3 py-2 text-left text-sm text-ink transition-colors hover:bg-raised focus-visible:bg-raised focus-visible:outline-none";

  return (
    <div ref={root} className="relative">
      <button
        ref={button}
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls="menu-conta"
        onClick={() => setOpen((o) => !o)}
        className="m-btn flex items-center gap-2.5 rounded-xl py-1.5 pl-1.5 pr-2 hover:bg-raised"
      >
        {me.student ? (
          <StudentAvatar value={me.student.avatar} size={34} />
        ) : (
          <span aria-hidden className="grid h-8 w-8 place-items-center rounded-full bg-primary-soft text-xs font-bold text-primary-strong">
            {initials(me.user.name)}
          </span>
        )}
        <span className="hidden text-left leading-tight sm:block">
          <span className="block max-w-[160px] truncate text-sm font-medium text-ink">{me.user.name}</span>
          <span className="block text-xs text-ink-muted">{ROLE_LABEL[me.user.role]}</span>
        </span>
        <IconChevron size={16} className={`text-ink-muted transition-transform duration-200 ${open ? "-rotate-90" : "rotate-90"}`} />
        <span className="sr-only">Menu da conta</span>
      </button>
      {open && (
        <div
          id="menu-conta"
          role="menu"
          aria-label="Conta"
          className="m-drop absolute right-0 z-30 mt-2 w-60 rounded-2xl border border-line/70 bg-surface p-1.5 shadow-lift"
        >
          <div className="px-3 pb-2 pt-1.5 sm:hidden">
            <div className="truncate text-sm font-medium text-ink">{me.user.name}</div>
            <div className="text-xs text-ink-muted">{ROLE_LABEL[me.user.role]}</div>
          </div>
          {me.student?.consent && (
            <Link role="menuitem" to="/aluno/conquistas?foto=1" className={item} onClick={() => setOpen(false)}>
              Foto de perfil
            </Link>
          )}
          <Link role="menuitem" to="/configuracoes" className={item} onClick={() => setOpen(false)}>
            Configurações
          </Link>
          <Link role="menuitem" to="/faq" className={item} onClick={() => setOpen(false)}>
            Ajuda
          </Link>
          <Link role="menuitem" to="/sobre" className={item} onClick={() => setOpen(false)}>
            Sobre nós
          </Link>
          <div className="my-1 h-px bg-line" />
          <button role="menuitem" type="button" className={item} onClick={logout}>
            Sair
          </button>
        </div>
      )}
    </div>
  );
}
