import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";

import { Link } from "react-router-dom";

import type { NodeState } from "../types";

/* Cores de status: sempre acompanhadas de ícone + rótulo (nunca só cor). */
const STATE: Record<NodeState, { label: string; icon: string; dot: string; chip: string }> = {
  bloqueado: { label: "Bloqueado", icon: "🔒", dot: "#9ca3af", chip: "bg-slate-100 text-slate-700 border-slate-200" },
  em_andamento: { label: "Em andamento", icon: "▶", dot: "#2563EB", chip: "bg-blue-50 text-blue-900 border-blue-200" },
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
        small ? "px-2 py-0.5 text-[0.6875rem]" : "px-2.5 py-1 text-xs"
      }`}
    >
      <span aria-hidden>{s.icon}</span>
      {s.label}
    </span>
  );
}

/**
 * Preenchimento de barra que avança ao aparecer (de `from`, padrão 0, até o valor) e a cada mudança.
 * Anda por transform (scaleX), nunca por largura. Quando sobe depois de já estar na tela (ou a partir
 * de `from`), um brilho passa uma vez pelo preenchimento. Parado sob "menos movimento".
 */
export function BarFill({ value, from = 0, className = "bg-primary" }: { value: number; from?: number; className?: string }) {
  const target = Math.max(0, Math.min(1, value));
  const [shown, setShown] = useState(Math.max(0, Math.min(1, from)));
  const [gain, setGain] = useState(0);
  const previous = useRef<number | null>(from > 0 ? from : null);
  useEffect(() => {
    // Um passo depois de montar, para o navegador pintar o ponto de partida e animar até o valor.
    const id = window.setTimeout(() => setShown(target), 30);
    if (previous.current !== null && target > previous.current + 0.005) setGain((g) => g + 1);
    previous.current = target;
    return () => window.clearTimeout(id);
  }, [target]);
  return (
    <div className="h-full overflow-hidden rounded-full">
      <div className={`m-bar relative h-full w-full overflow-hidden rounded-full ${className}`} style={{ transform: `scaleX(${shown})` }}>
        {gain > 0 && <span key={gain} aria-hidden className="m-sheen" />}
      </div>
    </div>
  );
}

/** Barra de domínio: preenchimento azul num trilho neutro, com marcas finas em 50% e 80%. */
export function MasteryBar({
  value,
  from,
  thresholds = true,
  height = 8,
}: {
  value: number;
  /** Valor de antes (ex.: domínio antes da resposta): a barra parte dele. */
  from?: number;
  thresholds?: boolean;
  height?: number;
}) {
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
      <BarFill value={width / 100} from={from} />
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

const CARD_TONE = {
  plain: "border-line/70 bg-surface",
  // Camadas com identidade: cobalto para estudo e acompanhamento, laranja para ação e progresso.
  cobalt: "border-primary/20 bg-primary-soft/70 dark:bg-primary-soft/60",
  warm: "border-accent/25 bg-accent-soft/80 dark:bg-accent-soft/60",
} as const;

export function Card({
  children,
  className = "",
  tone = "plain",
}: {
  children: ReactNode;
  className?: string;
  tone?: keyof typeof CARD_TONE;
}) {
  return (
    <section data-card className={`rounded-2xl border p-4 shadow-card ${CARD_TONE[tone]} ${className}`}>
      {children}
    </section>
  );
}

export function Spinner({ label = "Carregando…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 py-6 text-ink-muted" role="status">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-line border-t-primary" />
      {label}
    </div>
  );
}

export function ErrorBox({ message }: { message: string }) {
  return (
    <div role="alert" className="flex gap-2 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800">
      <span aria-hidden className="font-bold">!</span>
      <span>{message}</span>
    </div>
  );
}

export function Button({
  children,
  onClick,
  disabled,
  loading,
  variant = "primary",
  type = "button",
  className = "",
}: {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  /** Mostra um indicador e bloqueia novos cliques (ex.: requisição em andamento). */
  loading?: boolean;
  variant?: "primary" | "secondary" | "ghost" | "accent";
  type?: "button" | "submit";
  className?: string;
}) {
  const styles = {
    primary:
      "bg-primary text-white shadow-sm hover:bg-primary-hover active:bg-primary-strong disabled:bg-primary/40 disabled:shadow-none",
    // Laranja com texto escuro: o branco sobre #F97316 não passa no contraste AA.
    accent:
      "bg-accent text-accent-on shadow-sm hover:brightness-95 active:brightness-90 disabled:bg-accent/40 disabled:shadow-none",
    secondary:
      "border border-line bg-surface text-ink hover:border-slate-300 hover:bg-raised disabled:text-slate-400",
    ghost: "text-ink-muted hover:bg-raised hover:text-ink disabled:text-slate-300",
  }[variant];
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={`m-btn inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-surface disabled:cursor-not-allowed ${styles} ${className}`}
    >
      {loading && (
        <span aria-hidden className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
      )}
      {children}
    </button>
  );
}

const BADGE_TONE = {
  neutral: "border-line bg-raised text-ink-muted",
  primary: "border-primary/20 bg-primary-soft text-primary-strong",
  accent: "border-accent/30 bg-accent-soft text-accent-ink",
} as const;

export type BadgeTone = keyof typeof BADGE_TONE;

/** Etiqueta curta e escaneável (perfil, ano, status). A cor sempre acompanha um texto. */
export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: BadgeTone }) {
  return (
    <span
      className={`inline-flex items-center whitespace-nowrap rounded-full border px-2 py-0.5 text-[0.6875rem] font-medium leading-5 tabular-nums ${BADGE_TONE[tone] ?? BADGE_TONE.neutral}`}
    >
      {children}
    </span>
  );
}

/** Campo de formulário com rótulo visível, dica e erro ligados por aria-describedby. */
export function TextField({
  id,
  label,
  type = "text",
  value,
  onChange,
  onBlur,
  error,
  hint,
  autoComplete,
  inputMode,
  placeholder,
  trailing,
  autoFocus,
  min,
  max,
  required,
}: {
  id: string;
  label: string;
  type?: string;
  value: string;
  onChange: (value: string) => void;
  onBlur?: () => void;
  error?: string | null;
  hint?: string;
  autoComplete?: string;
  inputMode?: "email" | "text";
  placeholder?: string;
  trailing?: ReactNode;
  autoFocus?: boolean;
  min?: string;
  max?: string;
  required?: boolean;
}) {
  const describedBy = error ? `${id}-erro` : hint ? `${id}-dica` : undefined;
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-ink">
        {label}
      </label>
      <div className="relative">
        <input
          id={id}
          type={type}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onBlur={onBlur}
          autoComplete={autoComplete}
          inputMode={inputMode}
          placeholder={placeholder}
          autoFocus={autoFocus}
          min={min}
          max={max}
          aria-required={required || undefined}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy}
          className={`block w-full rounded-xl border bg-surface px-3.5 py-2.5 text-[0.9375rem] text-ink shadow-sm transition placeholder:text-slate-400 focus:outline-none focus:ring-4 ${
            trailing ? "pr-20" : ""
          } ${
            error
              ? "border-red-400 focus:border-red-500 focus:ring-red-100"
              : "border-line hover:border-slate-300 focus:border-primary focus:ring-primary/15"
          }`}
        />
        {trailing && <div className="absolute inset-y-0 right-1.5 flex items-center">{trailing}</div>}
      </div>
      {error ? (
        <p id={`${id}-erro`} className="mt-1.5 text-sm text-red-700">
          {error}
        </p>
      ) : (
        hint && (
          <p id={`${id}-dica`} className="mt-1.5 text-xs text-ink-muted">
            {hint}
          </p>
        )
      )}
    </div>
  );
}

export function CodeBadge({ code }: { code: string }) {
  return <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[0.6875rem] text-slate-600">{code}</span>;
}

/** Painel de aba: troca com um passo curto a cada aba (o `id` remonta o painel). */
export function TabPanel({ id, children, className = "" }: { id: string; children: ReactNode; className?: string }) {
  return (
    <div key={id} role="tabpanel" className={`m-tab-panel ${className}`}>
      {children}
    </div>
  );
}

/** Abas segmentadas (role=tablist). Os painéis ficam a cargo de quem usa (ver TabPanel). */
export function Tabs<T extends string>({
  tabs,
  value,
  onChange,
  label,
}: {
  tabs: readonly { id: T; label: string; count?: number }[];
  value: T;
  onChange: (id: T) => void;
  label: string;
}) {
  // O fundo da aba ativa é uma peça só que desliza até a aba escolhida (transform; a largura troca na hora).
  const listRef = useRef<HTMLDivElement>(null);
  const [pill, setPill] = useState<{ x: number; w: number } | null>(null);
  useLayoutEffect(() => {
    const measure = () => {
      const el = listRef.current?.querySelector<HTMLElement>('[aria-selected="true"]');
      if (el) setPill({ x: el.offsetLeft, w: el.offsetWidth });
    };
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [value, tabs.length]);
  return (
    <div ref={listRef} role="tablist" aria-label={label} className="relative flex gap-1 overflow-x-auto rounded-xl bg-raised p-1">
      {pill && (
        <span
          aria-hidden
          className="m-tab-pill absolute bottom-1 left-0 top-1 rounded-lg bg-surface shadow-card"
          style={{ width: pill.w, transform: `translateX(${pill.x}px)` }}
        />
      )}
      {tabs.map((t) => (
        <button
          key={t.id}
          type="button"
          role="tab"
          aria-selected={value === t.id}
          onClick={() => onChange(t.id)}
          className={`m-press relative flex min-w-fit flex-1 items-center justify-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-2 text-sm font-semibold transition-colors duration-150 ${
            value === t.id
              ? `m-indicator text-ink after:absolute after:inset-x-4 after:bottom-0.5 after:h-0.5 after:rounded-full after:bg-accent ${pill ? "" : "bg-surface shadow-card"}`
              : "text-ink-muted hover:text-ink"
          }`}
        >
          {t.label}
          {t.count !== undefined && (
            <span className="rounded-full bg-raised px-1.5 text-[0.6875rem] font-semibold tabular-nums text-ink-muted">{t.count}</span>
          )}
        </button>
      ))}
    </div>
  );
}

/** Título de página das áreas logadas, com uma linha de contexto opcional e ação à direita. */
export function PageHeader({ title, description, action }: { title: string; description?: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-3">
      <div className="min-w-0">
        <h1 className="text-2xl font-semibold text-ink">{title}</h1>
        {description && <p className="mt-1 text-sm text-ink-muted">{description}</p>}
      </div>
      {action}
    </div>
  );
}

/** Lista suspensa com rótulo visível, no mesmo estilo do TextField. */
export function SelectField({
  id,
  label,
  value,
  onChange,
  options,
  error,
  hint,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: { value: string; label: string }[];
  error?: string | null;
  hint?: string;
}) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-ink">
        {label}
      </label>
      <select
        id={id}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${id}-erro` : hint ? `${id}-dica` : undefined}
        className={`block w-full rounded-xl border bg-surface px-3 py-2.5 text-[0.9375rem] text-ink shadow-sm transition focus:outline-none focus:ring-4 ${
          error ? "border-red-400 focus:ring-red-100" : "border-line hover:border-slate-300 focus:border-primary focus:ring-primary/15"
        }`}
      >
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
      {error ? (
        <p id={`${id}-erro`} className="mt-1.5 text-sm text-red-700">
          {error}
        </p>
      ) : (
        hint && (
          <p id={`${id}-dica`} className="mt-1.5 text-xs text-ink-muted">
            {hint}
          </p>
        )
      )}
    </div>
  );
}

/** Volta para a tela de cima (lista, trilha), com área de toque confortável. */
export function BackLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link
      to={to}
      className="group -ml-2 inline-flex min-h-[44px] items-center gap-1 rounded-lg px-2 text-sm font-semibold text-primary-ink hover:bg-raised"
    >
      <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden className="transition-transform group-hover:-translate-x-0.5">
        <path d="m15 6-6 6 6 6" />
      </svg>
      {children}
    </Link>
  );
}
