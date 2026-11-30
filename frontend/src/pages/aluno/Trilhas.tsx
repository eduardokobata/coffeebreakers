import { useState, type CSSProperties } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { useAuth } from "../../auth";
import { IconChevron } from "../../components/icons";
import { Badge, CodeBadge, ErrorBox, MasteryBar, Spinner, Tabs, stateInfo } from "../../components/ui";
import { DISCIPLINES, pct, useApi } from "../../hooks";
import type { NodeState, Progress, TreeChapter } from "../../types";

/** Ordem da legenda: do que já foi feito ao que ainda não abriu. */
const STATE_ORDER: NodeState[] = ["concluido", "concluido_enfraquecendo", "em_andamento", "em_remediacao", "bloqueado"];

function StateDot({ state, size = 28 }: { state: NodeState; size?: number }) {
  const s = stateInfo(state);
  const locked = state === "bloqueado";
  return (
    <span
      aria-hidden
      className="grid shrink-0 place-items-center rounded-full text-[0.75rem] font-bold"
      style={{
        width: size,
        height: size,
        background: locked ? "transparent" : s.dot,
        // O amarelo de "revisar" pede ícone escuro; os demais, branco.
        color: locked ? "rgb(var(--color-ink-muted))" : state === "concluido_enfraquecendo" ? "#1c1406" : "#fff",
        boxShadow: locked ? "inset 0 0 0 2px rgb(var(--color-line))" : undefined,
      }}
    >
      {s.icon}
    </span>
  );
}

/** Grafo da disciplina como trilha: Capítulo > Seção > Habilidade, com estado e domínio de cada uma. */
export default function Trilhas() {
  const { disciplina = "matematica" } = useParams();
  const navigate = useNavigate();
  const { me } = useAuth();
  const tree = useApi<TreeChapter[]>(`/api/grafo/${disciplina}/arvore`);
  const progress = useApi<Progress>(`/api/alunos/${me!.user.id}/progresso`);
  const [open, setOpen] = useState<Record<string, boolean>>({});

  const ready = tree.data && progress.data;
  const nodes = ready ? tree.data!.flatMap((ch) => ch.sections.flatMap((s) => s.nodes)) : [];
  const counts = nodes.reduce<Partial<Record<NodeState, number>>>((acc, n) => {
    const st = progress.data!.nodes[n.id]?.state;
    if (st) acc[st] = (acc[st] ?? 0) + 1;
    return acc;
  }, {});

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="m-rise flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-ink">Trilhas</h1>
          <p className="mt-1 text-sm text-ink-muted">Cada habilidade abre quando as bases dela chegam a 80% de domínio.</p>
        </div>
        <div className="w-full sm:w-80">
          <Tabs
            label="Disciplina"
            tabs={DISCIPLINES.map((d) => ({ id: d.id, label: d.title }))}
            value={disciplina}
            onChange={(id) => navigate(`/aluno/trilhas/${id}`)}
          />
        </div>
      </div>

      {(tree.loading || progress.loading) && <Spinner />}
      {(tree.error || progress.error) && <ErrorBox message="Não foi possível carregar a trilha." />}

      {ready && (
        <ul className="m-rise flex flex-wrap gap-x-5 gap-y-2 text-sm text-ink-muted" aria-label="Legenda e contagem" style={{ "--d": "60ms" } as CSSProperties}>
          {STATE_ORDER.filter((s) => counts[s]).map((s) => (
            <li key={s} className="flex items-center gap-2">
              <StateDot state={s} size={20} />
              {stateInfo(s).label}
              <span className="font-semibold tabular-nums text-ink">{counts[s]}</span>
            </li>
          ))}
        </ul>
      )}

      {ready &&
        tree.data!.map((ch, i) => {
          const chMastery = progress.data!.chapters.find((c) => c.id === ch.id)?.mastery ?? 0;
          const chNodes = ch.sections.flatMap((s) => s.nodes);
          const done = chNodes.filter((n) => progress.data!.nodes[n.id]?.state === "concluido").length;
          const isOpen = open[ch.id] ?? true;
          return (
            <section
              key={ch.id}
              aria-labelledby={`cap-${ch.id}`}
              className="m-rise overflow-hidden rounded-3xl border border-line/70 bg-surface shadow-card"
              style={{ "--d": `${120 + Math.min(i, 6) * 60}ms` } as CSSProperties}
            >
              <button
                className="flex w-full items-center gap-4 p-5 text-left transition-colors hover:bg-raised/60 sm:p-6"
                onClick={() => setOpen({ ...open, [ch.id]: !isOpen })}
                aria-expanded={isOpen}
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                    <h2 id={`cap-${ch.id}`} className="text-lg font-semibold text-ink">
                      {ch.title}
                    </h2>
                    <span className="text-sm text-ink-muted">
                      {done} de {chNodes.length} concluídas ·{" "}
                      <span className="font-semibold tabular-nums text-ink">{pct(chMastery)}</span>
                    </span>
                  </div>
                  {/* Faixa da trilha: um segmento por habilidade, na ordem, com a cor do estado. */}
                  <div className="mt-3 flex gap-1" aria-hidden>
                    {chNodes.map((n) => {
                      const st = progress.data!.nodes[n.id]?.state ?? "bloqueado";
                      return (
                        <span
                          key={n.id}
                          className="h-2 flex-1 rounded-full"
                          style={{ background: st === "bloqueado" ? "rgb(var(--color-line))" : stateInfo(st).dot }}
                        />
                      );
                    })}
                  </div>
                </div>
                <IconChevron size={20} className={`shrink-0 text-ink-muted transition-transform duration-200 ${isOpen ? "rotate-90" : ""}`} />
              </button>

              {isOpen && (
                <div className="space-y-6 border-t border-line/70 px-5 pb-6 pt-5 sm:px-6">
                  {ch.sections.map((sec) => (
                    <div key={sec.id}>
                      <h3 className="mb-3 text-sm font-semibold text-ink-muted">
                        {sec.title}
                        {sec.campo && <span className="font-normal"> · campo {sec.campo}</span>}
                      </h3>
                      <ol className="relative">
                        {sec.nodes.map((n, i) => {
                          const p = progress.data!.nodes[n.id];
                          const cross = n.prerequisites.filter((pre) => pre.cross_chapter);
                          const last = i === sec.nodes.length - 1;
                          return (
                            <li key={n.id} className="relative flex gap-4 pb-2">
                              {/* Linha que liga uma habilidade à seguinte. */}
                              {!last && <span aria-hidden className="absolute left-[13px] top-8 h-[calc(100%-1.5rem)] w-0.5 rounded-full bg-line" />}
                              <div className="pt-3">
                                <StateDot state={p.state} />
                              </div>
                              <Link
                                to={`/aluno/no/${n.id}`}
                                className={`m-lift block min-w-0 flex-1 rounded-2xl border border-transparent p-3 transition-colors hover:bg-raised/70 ${
                                  p.state === "bloqueado" ? "opacity-75" : ""
                                }`}
                              >
                                <div className="flex flex-wrap items-start justify-between gap-x-3 gap-y-1">
                                  <span className="font-medium text-ink">{n.title}</span>
                                  <span className="shrink-0 text-sm font-semibold tabular-nums text-ink">{pct(p.mastery)}</span>
                                </div>
                                <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-ink-muted">
                                  <span>{stateInfo(p.state).label}</span>
                                  <span aria-hidden>·</span>
                                  <CodeBadge code={n.id} />
                                  <span>{n.grade === n.grade_max ? `${n.grade}º ano` : `${n.grade}º–${n.grade_max}º ano`}</span>
                                  {p.provisional && <Badge>Provisório: estimado no nivelamento</Badge>}
                                </div>
                                <div className="mt-2.5">
                                  <MasteryBar value={p.mastery} height={6} />
                                </div>
                                {cross.length > 0 && (
                                  <p className="mt-2 text-xs text-ink-muted">
                                    <span aria-hidden>↗ </span>Também depende de{" "}
                                    {cross.map((c, j) => (
                                      <span key={c.id}>
                                        {j > 0 && ", "}
                                        <span className="font-medium text-ink">{c.title}</span> ({c.chapter})
                                      </span>
                                    ))}
                                  </p>
                                )}
                              </Link>
                            </li>
                          );
                        })}
                      </ol>
                    </div>
                  ))}
                </div>
              )}
            </section>
          );
        })}

      {disciplina === "lingua_portuguesa" && (
        <p className="text-center text-xs text-ink-muted">
          A organização de Língua Portuguesa em capítulos ainda está em validação pelos professores.
        </p>
      )}
    </div>
  );
}
