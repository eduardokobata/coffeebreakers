import type { ReactNode } from "react";

import type { NodeState } from "../types";

/* Cores de status: sempre acompanhadas de ícone + rótulo (nunca só cor). */
const STATE: Record<NodeState, { label: string; icon: string; dot: string; chip: string }> = {
  bloqueado: { label: "Bloqueado", icon: "🔒", dot: "#9ca3af", chip: "bg-slate-100 text-slate-700 border-slate-200" },
  em_andamento: { label: "Em andamento", icon: "▶", dot: "#2a78d6", chip: "bg-blue-50 text-blue-900 border-blue-200" },
  concluido: { label: "Concluído", icon: "✓", dot: "#0ca30c", chip: "bg-green-50 text-green-900 border-green-200" },
  concluido_enfraquecendo: {
    label: "Concluído · revisar",
    icon: "↺",
    dot: "#fab219",
    chip: "bg-amber-50 text-amber-900 border-amber-200",
  },
  em_remediacao: { label: "Reforço", icon: "✚", dot: "#ec835a", chip: "bg-orange-50 text-orange-900 border-orange-200" },
};

export function stateInfo(state: NodeState) {
  return STATE[state];
}

export function StateChip({ state, small }: { state: NodeState; small?: boolean }) {
  const s = STATE[state];
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border font-medium ${s.chip} ${
        small ? "px-2 py-0.5 text-[11px]" : "px-2.5 py-1 text-xs"
      }`}
    >
      <span aria-hidden>{s.icon}</span>
      {s.label}
    </span>
  );
}

/** Barra de domínio: preenchimento azul num trilho neutro, com marcas finas em 50% e 80%. */
export function MasteryBar({ value, thresholds = true, height = 8 }: { value: number; thresholds?: boolean; height?: number }) {
  const width = Math.max(0, Math.min(1, value)) * 100;
  return (
    <div
      className="relative w-full rounded-full bg-slate-200"
      style={{ height }}
      role="meter"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(width)}
      aria-label="domínio"
    >
      <div className="h-full rounded-full bg-[#2a78d6] transition-all duration-500" style={{ width: `${width}%` }} />
      {thresholds &&
        [50, 80].map((t) => (
          <span
            key={t}
            className="absolute top-[-2px] w-[2px] rounded bg-slate-500/60"
            style={{ left: `${t}%`, height: height + 4 }}
            title={t === 80 ? "80%: conclui o nó" : "50%: abaixo disso, reforço"}
          />
        ))}
    </div>
  );
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`rounded-2xl border border-slate-200 bg-white p-4 shadow-sm ${className}`}>{children}</section>;
}

export function Spinner({ label = "Carregando…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 py-6 text-slate-500" role="status">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-slate-300 border-t-[#2a78d6]" />
      {label}
    </div>
  );
}

export function ErrorBox({ message }: { message: string }) {
  return <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800">{message}</div>;
}

export function Button({
  children,
  onClick,
  disabled,
  variant = "primary",
  type = "button",
  className = "",
}: {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  variant?: "primary" | "secondary" | "ghost";
  type?: "button" | "submit";
  className?: string;
}) {
  const styles = {
    primary: "bg-[#2a78d6] text-white hover:bg-[#256abf] disabled:bg-slate-300",
    secondary: "border border-slate-300 bg-white text-slate-800 hover:bg-slate-50 disabled:text-slate-400",
    ghost: "text-slate-600 hover:bg-slate-100 disabled:text-slate-300",
  }[variant];
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`rounded-xl px-4 py-2.5 text-sm font-semibold transition ${styles} ${className}`}
    >
      {children}
    </button>
  );
}

export function CodeBadge({ code }: { code: string }) {
  return <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-600">{code}</span>;
}
