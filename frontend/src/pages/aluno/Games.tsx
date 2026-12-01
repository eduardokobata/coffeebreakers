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

/** "frações e decimais" → "Frações e decimais". */
const cap = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);

/** Rótulo do botão de jogar, conforme já jogou ou não. */
const playLabel = (g: GameInfo) => (g.plays ? "Jogar de novo" : "Jogar");

/** Uma habilidade dentro do cartão do jogo: a linha inteira é o link para a partida. */
function ModeRow({ g }: { g: GameInfo }) {
  const inner = (
    <>
      <span className="min-w-0 flex-1">
        <span className="block font-medium text-ink">{cap(g.mode_label)}</span>
        <span className="block truncate text-xs text-ink-muted" title={g.node_title}>
          {g.plays ? `Jogado ${g.plays}× · ` : ""}
          {g.node_title}
        </span>
      </span>
      {g.available ? (
        <span className="m-btn shrink-0 rounded-full bg-accent px-4 py-1.5 text-sm font-semibold text-accent-on group-hover:brightness-95">
          {playLabel(g)}
        </span>
      ) : (
        <span className="flex shrink-0 items-center gap-1 text-xs font-medium text-ink-muted">
          <span aria-hidden>🔒</span> Abre com a habilidade
        </span>
      )}
    </>
  );
  const row = "flex min-h-[56px] items-center gap-3 rounded-xl px-3 py-2";
  return g.available ? (
    <Link
      to={gamePath(g)}
      className={`group m-press ${row} transition-colors hover:bg-raised`}
      aria-label={`${playLabel(g)} ${g.title}: ${g.mode_label}`}
    >
      {inner}
    </Link>
  ) : (
    <div className={`${row} opacity-75`}>{inner}</div>
  );
}

/** Um jogo (mecânica) com todas as habilidades que ele treina. */
function GameCard({ games }: { games: GameInfo[] }) {
  const g = games[0];
  const anyOpen = games.some((x) => x.available);
  return (
    <article data-card className="flex h-full flex-col overflow-hidden rounded-3xl border border-line/70 bg-surface shadow-card">
      <div className={`flex items-center gap-5 px-5 py-4 ${anyOpen ? COVER[g.template_id] ?? "bg-primary-soft/70" : "bg-raised"}`}>
        <div className={`h-16 w-28 shrink-0 ${anyOpen ? "" : "grayscale"}`} aria-hidden>
          {ART[g.template_id]}
        </div>
        <div className="min-w-0">
          <h3 className="text-lg font-semibold leading-snug text-ink">{g.title}</h3>
          <p className="text-sm text-ink-muted">
            {games.length === 1 ? "1 habilidade" : `${games.length} habilidades`}
          </p>
        </div>
      </div>
      <p className="px-5 pt-4 text-sm leading-relaxed text-ink-muted">{g.mechanic}</p>
      <ul className="mt-2 flex-1 space-y-1 px-2 pb-3">
        {games.map((x) => (
          <li key={`${x.mode}-${x.node_id}`}>
            <ModeRow g={x} />
          </li>
        ))}
      </ul>
    </article>
  );
}

/** Destaque do topo: jogos das habilidades que o aluno está estudando ou precisa revisar. */
function SuggestedCard({ g }: { g: GameInfo }) {
  return (
    <Link to={gamePath(g)} className="group block h-full rounded-3xl" aria-label={`${playLabel(g)} ${g.title}: ${g.mode_label}`}>
      <article data-card className="flex h-full items-center gap-4 rounded-3xl border border-accent/25 bg-surface p-4 shadow-card">
        <div className={`grid h-16 w-20 shrink-0 place-items-center rounded-2xl p-2 ${COVER[g.template_id] ?? "bg-primary-soft/70"}`} aria-hidden>
          {ART[g.template_id]}
        </div>
        <div className="min-w-0 flex-1">
          <h3 className="font-semibold leading-snug text-ink">{g.title}</h3>
          <p className="truncate text-sm text-primary-ink">{cap(g.mode_label)}</p>
          {g.state && (
            <span className="mt-1 inline-block">
              <StateChip state={g.state} small />
            </span>
          )}
        </div>
        <span className="m-btn shrink-0 rounded-full bg-accent px-4 py-1.5 text-sm font-semibold text-accent-on group-hover:brightness-95">
          Jogar
        </span>
      </article>
    </Link>
  );
}

/** Agrupa as partidas pela mecânica, mantendo a ordem em que cada jogo aparece primeiro. */
function byTemplate(games: GameInfo[]): GameInfo[][] {
  const groups = new Map<string, GameInfo[]>();
  for (const g of games) groups.set(g.template_id, [...(groups.get(g.template_id) ?? []), g]);
  return [...groups.values()].map((list) =>
    list.sort((a, b) => Number(Boolean(b.available)) - Number(Boolean(a.available))),
  );
}

const SUGGEST_ORDER = ["em_remediacao", "concluido_enfraquecendo", "em_andamento"];

export default function Games() {
  const { data, error, loading } = useApi<GameInfo[]>("/api/minijogos");
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message="Não foi possível carregar os jogos." />;
  const open = data.filter((g) => g.available).length;
  const suggested = data
    .filter((g) => g.available && g.state && SUGGEST_ORDER.includes(g.state))
    .sort((a, b) => SUGGEST_ORDER.indexOf(a.state!) - SUGGEST_ORDER.indexOf(b.state!) || (a.plays ?? 0) - (b.plays ?? 0))
    .slice(0, 3);

  return (
    <div className="mx-auto max-w-5xl space-y-10">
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

      {suggested.length > 0 && (
        <section aria-labelledby="jogos-agora" className="m-rise" style={{ "--d": "60ms" } as CSSProperties}>
          <h2 id="jogos-agora" className="section-mark text-lg font-semibold text-ink">
            Para treinar agora
          </h2>
          <p className="mb-4 mt-1 text-sm text-ink-muted">Jogos das habilidades que você está estudando ou precisa revisar.</p>
          <ul className="grid gap-4 md:grid-cols-3">
            {suggested.map((g) => (
              <li key={`${g.template_id}-${g.mode}-${g.node_id}`}>
                <SuggestedCard g={g} />
              </li>
            ))}
          </ul>
        </section>
      )}

      {DISCIPLINES.map((d, i) => {
        const groups = byTemplate(data.filter((g) => g.discipline === d.id));
        if (!groups.length) return null;
        return (
          <section key={d.id} aria-labelledby={`jogos-${d.id}`} className="m-rise" style={{ "--d": `${120 + i * 80}ms` } as CSSProperties}>
            <h2 id={`jogos-${d.id}`} className="section-mark mb-4 text-lg font-semibold text-ink">
              {d.title}
            </h2>
            <ul className="m-stagger grid gap-4 md:grid-cols-2">
              {groups.map((list) => (
                <li key={list[0].template_id}>
                  <GameCard games={list} />
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </div>
  );
}
