import type { CSSProperties, ReactNode } from "react";
import { Link } from "react-router-dom";

import { BarFill, ErrorBox, Spinner, StateChip } from "../../components/ui";
import { DISCIPLINES, useApi } from "../../hooks";
import type { GameInfo } from "../../types";

export function gamePath(g: GameInfo) {
  return `/aluno/jogos/${g.template_id}/${g.mode}/${g.node_id}`;
}

/* Pictogramas da mecânica de cada jogo, desenhados nas cores da marca (decorativos). */
const ART: Record<string, ReactNode> = {
  reta_numerica: (
    <svg viewBox="0 0 120 64" className="h-full w-full">
      <line x1="10" y1="40" x2="110" y2="40" className="stroke-primary" strokeWidth="4" strokeLinecap="round" />
      {[10, 35, 60, 85, 110].map((x) => (
        <line key={x} x1={x} y1="32" x2={x} y2="48" className="stroke-primary" strokeWidth="3" strokeLinecap="round" />
      ))}
      <circle cx="72" cy="40" r="8" className="fill-accent" />
      <path d="M72 14v12" className="stroke-accent" strokeWidth="3" strokeLinecap="round" />
    </svg>
  ),
  pares_memoria: (
    <svg viewBox="0 0 120 64" className="h-full w-full">
      <rect x="22" y="10" width="34" height="46" rx="7" className="fill-primary" transform="rotate(-8 39 33)" />
      <rect x="64" y="10" width="34" height="46" rx="7" className="fill-surface stroke-primary" strokeWidth="3" transform="rotate(7 81 33)" />
      <text x="81" y="40" textAnchor="middle" fontSize="18" fontWeight="700" className="fill-accent" transform="rotate(7 81 33)">
        ½
      </text>
    </svg>
  ),
  balanca: (
    <svg viewBox="0 0 120 64" className="h-full w-full">
      <path d="M60 10v44M40 56h40" className="stroke-primary" strokeWidth="4" strokeLinecap="round" />
      <path d="M22 20h76" className="stroke-primary" strokeWidth="4" strokeLinecap="round" />
      <path d="M22 20 12 40h20zM98 20l-10 20h20z" className="fill-primary/20 stroke-primary" strokeWidth="2.5" strokeLinejoin="round" />
      <rect x="15" y="30" width="14" height="10" rx="2" className="fill-accent" />
      <circle cx="98" cy="35" r="5" className="fill-accent" />
    </svg>
  ),
  chuva_respostas: (
    <svg viewBox="0 0 120 64" className="h-full w-full">
      {[
        [24, 14, "primary"],
        [52, 30, "accent"],
        [80, 10, "primary"],
        [100, 34, "primary"],
        [38, 44, "primary"],
      ].map(([x, y, c]) => (
        <rect key={`${x}`} x={Number(x) - 9} y={Number(y)} width="18" height="14" rx="4" className={c === "accent" ? "fill-accent" : "fill-primary"} />
      ))}
      <path d="M10 60h100" className="stroke-primary/40" strokeWidth="3" strokeLinecap="round" />
    </svg>
  ),
  palavra_secreta: (
    <svg viewBox="0 0 120 64" className="h-full w-full">
      {["M", "A", "R", "C"].map((l, i) => (
        <g key={l}>
          <rect x={8 + i * 27} y="16" width="23" height="30" rx="5" className={i === 2 ? "fill-accent" : "fill-primary"} />
          <text x={19.5 + i * 27} y="37" textAnchor="middle" fontSize="15" fontWeight="700" className={i === 2 ? "fill-accent-on" : "fill-white"}>
            {l}
          </text>
        </g>
      ))}
    </svg>
  ),
};

/** Capa em cobalto (raciocínio, números) ou laranja (rapidez, memória), para dar ritmo à grade. */
const COVER: Record<string, string> = {
  reta_numerica: "bg-primary-soft/70",
  balanca: "bg-primary-soft/70",
  pares_memoria: "bg-accent-soft/80",
  chuva_respostas: "bg-accent-soft/80",
  palavra_secreta: "bg-primary-soft/70",
};

function GameCard({ g }: { g: GameInfo }) {
  const body = (
    <article
      data-card
      className={`flex h-full flex-col overflow-hidden rounded-3xl border border-line/70 bg-surface shadow-card ${
        g.available ? "" : "opacity-75"
      }`}
    >
      <div className={`relative h-28 px-6 py-4 ${g.available ? COVER[g.template_id] ?? "bg-primary-soft/70" : "bg-raised"}`}>
        <div className={`h-full max-w-[9rem] ${g.available ? "" : "grayscale"}`} aria-hidden>
          {ART[g.template_id]}
        </div>
        {g.state && (
          <span className="absolute right-4 top-4">
            <StateChip state={g.state} small />
          </span>
        )}
      </div>
      <div className="flex flex-1 flex-col p-5">
        <h3 className="text-lg font-semibold leading-snug text-ink">{g.title}</h3>
        <p className="text-sm font-medium text-primary-ink">{g.mode_label}</p>
        <p className="mt-2 flex-1 text-sm leading-relaxed text-ink-muted">{g.mechanic}</p>
        <div className="mt-4 flex items-center justify-between gap-3 border-t border-line/70 pt-4">
          <span className="min-w-0 truncate text-xs text-ink-muted" title={g.node_title}>
            {g.plays ? `Jogado ${g.plays}× · ` : ""}
            {g.node_title}
          </span>
          {g.available ? (
            <span className="m-btn shrink-0 rounded-full bg-accent px-4 py-1.5 text-sm font-semibold text-accent-on group-hover:brightness-95">
              {g.plays ? "Jogar de novo" : "Jogar"}
            </span>
          ) : (
            <span className="shrink-0 text-xs font-medium text-ink-muted">Abre com a habilidade</span>
          )}
        </div>
      </div>
    </article>
  );
  return g.available ? (
    <Link to={gamePath(g)} className="group block h-full rounded-3xl" aria-label={`Jogar ${g.title}, ${g.mode_label}`}>
      {body}
    </Link>
  ) : (
    <div className="h-full" aria-label={`${g.title}, ${g.mode_label}: bloqueado até a habilidade ${g.node_title}`}>
      {body}
    </div>
  );
}

export default function Games() {
  const { data, error, loading } = useApi<GameInfo[]>("/api/minijogos");
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message="Não foi possível carregar os jogos." />;
  const open = data.filter((g) => g.available).length;

  return (
    <div className="mx-auto max-w-5xl space-y-8">
      <div className="m-rise flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-ink">Jogos</h1>
          <p className="mt-1 max-w-xl text-sm text-ink-muted">
            Cada jogo treina uma habilidade. No fim da partida vem um desafio, e ele conta para o seu domínio.
          </p>
        </div>
        <div className="w-full sm:w-64">
          <div className="flex items-baseline justify-between text-sm">
            <span className="text-ink-muted">Liberados</span>
            <span className="font-semibold tabular-nums text-ink">
              {open} de {data.length}
            </span>
          </div>
          <div className="mt-1.5 h-2 rounded-full bg-raised">
            <BarFill value={data.length ? open / data.length : 0} className="bg-accent" />
          </div>
        </div>
      </div>

      {DISCIPLINES.map((d, i) => {
        const games = data
          .filter((g) => g.discipline === d.id)
          .sort((a, b) => Number(Boolean(b.available)) - Number(Boolean(a.available)));
        if (!games.length) return null;
        return (
          <section key={d.id} aria-labelledby={`jogos-${d.id}`} className="m-rise" style={{ "--d": `${80 + i * 80}ms` } as CSSProperties}>
            <h2 id={`jogos-${d.id}`} className="section-mark mb-4 text-lg font-semibold text-ink">
              {d.title}
            </h2>
            <ul className="m-stagger grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {games.map((g) => (
                <li key={`${g.template_id}-${g.mode}-${g.node_id}`}>
                  <GameCard g={g} />
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </div>
  );
}
