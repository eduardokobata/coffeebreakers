import { useState, type CSSProperties } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { useAuth } from "../../auth";
import { IconChevron } from "../../components/icons";
import { TrailMap } from "../../components/TrailMap";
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

/** Rola até um elemento, sem animar sob "menos movimento". */
function scrollToEl(el: Element | null | undefined, block: ScrollLogicalPosition = "start") {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches || document.documentElement.dataset.motion === "reduzido";
  el?.scrollIntoView({ block, behavior: reduce ? "auto" : "smooth" });
}

/**
 * Atalhos dos capítulos, presos abaixo do cabeçalho: a trilha é longa e cada capítulo fica a um toque.
 * No mapa, o primeiro atalho volta para a habilidade em que o aluno parou.
 */
function ChapterJump({
  chapters,
  showHere,
  onOpen,
}: {
  chapters: { id: string; title: string; mastery: number }[];
  showHere: boolean;
  onOpen: (id: string) => void;
}) {
  const chip =
    "m-press flex min-h-[40px] shrink-0 items-center gap-2 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors";
  return (
    <nav aria-label="Capítulos" className="sticky top-16 z-10 -mx-4 bg-canvas/90 px-4 py-2 backdrop-blur sm:-mx-6 sm:px-6">
      <div className="flex gap-2 overflow-x-auto pb-1 [scrollbar-width:thin]">
        {showHere && (
          <button
            type="button"
            className={`${chip} border-primary/30 bg-primary-soft text-primary-ink hover:border-primary/60`}
            onClick={() => scrollToEl(document.querySelector('[data-here="true"]'), "center")}
          >
            <span aria-hidden>▶</span> Onde parei
          </button>
        )}
        {chapters.map((c, i) => (
          <button
            key={c.id}
            type="button"
            className={`${chip} border-line/70 bg-surface text-ink hover:border-primary/40`}
            onClick={() => {
              onOpen(c.id);
              // Espera o capítulo abrir (na lista) antes de rolar.
              window.setTimeout(() => scrollToEl(document.getElementById(`trilha-${c.id}`)), 30);
            }}
          >
            <span className="text-ink-muted tabular-nums">{i + 1}</span>
            {c.title}
            <span className="font-semibold tabular-nums text-primary-ink">{pct(c.mastery)}</span>
          </button>
        ))}
      </div>
    </nav>
  );
}

type View = "mapa" | "lista";
const VIEW_KEY = "trilhas:visao";

function savedView(): View {
  try {
    return localStorage.getItem(VIEW_KEY) === "lista" ? "lista" : "mapa";
  } catch {
    return "mapa";
  }
}

/** Grafo da disciplina como trilha: Capítulo > Seção > Habilidade, com estado e domínio de cada uma. */
export default function Trilhas() {
  const { disciplina = "matematica" } = useParams();
  const navigate = useNavigate();
  const { me } = useAuth();
  const tree = useApi<TreeChapter[]>(`/api/grafo/${disciplina}/arvore`);
  const progress = useApi<Progress>(`/api/alunos/${me!.user.id}/progresso`);
  const [open, setOpen] = useState<Record<string, boolean>>({});
  const [view, setViewState] = useState<View>(savedView);
  const [filter, setFilter] = useState<NodeState | null>(null);
  const setView = (v: View) => {
    setViewState(v);
    try {
      localStorage.setItem(VIEW_KEY, v);
    } catch {
      /* sem armazenamento: vale só nesta visita */
    }
  };

  const ready = tree.data && progress.data;
  const nodes = ready ? tree.data!.flatMap((ch) => ch.sections.flatMap((s) => s.nodes)) : [];
  const counts = nodes.reduce<Partial<Record<NodeState, number>>>((acc, n) => {
    const st = progress.data!.nodes[n.id]?.state;
    if (st) acc[st] = (acc[st] ?? 0) + 1;
    return acc;
  }, {});
  const toReview = ready ? nodes.filter((n) => progress.data!.nodes[n.id]?.state === "concluido_enfraquecendo") : [];
  const matches = (id: string) => !filter || progress.data!.nodes[id]?.state === filter;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="m-rise flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-ink">Trilhas</h1>
          <p className="mt-1 text-sm text-ink-muted">Cada habilidade abre quando as bases dela chegam a 80% de domínio.</p>
        </div>
        <div className="flex w-full flex-col gap-2 sm:w-auto sm:flex-row">
          <div className="sm:w-80">
            <Tabs
              label="Disciplina"
              tabs={DISCIPLINES.map((d) => ({ id: d.id, label: d.title }))}
              value={disciplina}
              onChange={(id) => {
                setFilter(null);
                navigate(`/aluno/trilhas/${id}`);
              }}
            />
          </div>
          <div className="sm:w-44">
            <Tabs<View>
              label="Visualização"
              tabs={[
                { id: "mapa", label: "Mapa" },
                { id: "lista", label: "Lista" },
              ]}
              value={view}
              onChange={setView}
            />
          </div>
        </div>
      </div>

      {(tree.loading || progress.loading) && <Spinner />}
      {(tree.error || progress.error) && <ErrorBox message="Não foi possível carregar a trilha." />}

      {ready && toReview.length > 0 && (
        <section
          aria-labelledby="para-revisar"
          className="m-rise rounded-3xl border border-[#fab219]/50 bg-[#fab219]/10 p-5 sm:p-6"
          style={{ "--d": "40ms" } as CSSProperties}
        >
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 id="para-revisar" className="flex items-center gap-2 font-semibold text-ink">
              <StateDot state="concluido_enfraquecendo" size={24} />
              {toReview.length === 1 ? "1 habilidade pede revisão" : `${toReview.length} habilidades pedem revisão`}
            </h2>
            <p className="text-sm text-ink-muted">Você já concluiu, mas o domínio está caindo. Uma rodada rápida resolve.</p>
          </div>
          <ul className="mt-4 grid gap-2 sm:grid-cols-2">
            {toReview.slice(0, 6).map((n) => (
              <li key={n.id}>
                <Link
                  to={`/aluno/estudar?no=${n.id}`}
                  className="m-lift flex items-center justify-between gap-3 rounded-2xl border border-line/70 bg-surface px-4 py-3 hover:border-[#fab219]"
                >
                  <span className="min-w-0">
                    <span className="block truncate text-sm font-medium text-ink">{n.title}</span>
                    <span className="text-xs tabular-nums text-ink-muted">{pct(progress.data!.nodes[n.id].mastery)} de domínio</span>
                  </span>
                  <span className="shrink-0 rounded-full bg-[#fab219] px-3 py-1 text-xs font-bold text-[#1c1406]">Revisar</span>
                </Link>
              </li>
            ))}
          </ul>
          {toReview.length > 6 && (
            <button type="button" className="mt-3 text-sm font-semibold text-primary-ink" onClick={() => setFilter("concluido_enfraquecendo")}>
              Ver todas as {toReview.length} na trilha
            </button>
          )}
        </section>
      )}

      {ready && (
        <div className="m-rise flex flex-wrap items-center gap-2 text-sm" style={{ "--d": "60ms" } as CSSProperties}>
          <span className="mr-1 text-ink-muted">{view === "mapa" ? "Destacar:" : "Mostrar:"}</span>
          {STATE_ORDER.filter((s) => counts[s]).map((s) => {
            const on = filter === s;
            return (
              <button
                key={s}
                type="button"
                aria-pressed={on}
                onClick={() => setFilter(on ? null : s)}
                className={`m-press flex items-center gap-2 rounded-full border px-3 py-1.5 transition-colors ${
                  on ? "border-ink/40 bg-raised text-ink" : "border-line/70 text-ink-muted hover:bg-raised/60"
                }`}
              >
                <StateDot state={s} size={18} />
                {stateInfo(s).label}
                <span className="font-semibold tabular-nums text-ink">{counts[s]}</span>
              </button>
            );
          })}
          {filter && (
            <button type="button" className="px-2 py-1.5 font-semibold text-primary-ink" onClick={() => setFilter(null)}>
              Limpar
            </button>
          )}
        </div>
      )}

      {ready && (
        <ChapterJump
          chapters={tree.data!.map((ch) => ({
            id: ch.id,
            title: ch.title,
            mastery: progress.data!.chapters.find((c) => c.id === ch.id)?.mastery ?? 0,
          }))}
          showHere={view === "mapa"}
          onOpen={(id) => setOpen((o) => ({ ...o, [id]: true }))}
        />
      )}

      {ready && view === "mapa" && (
        <TrailMap
          tree={tree.data!}
          progress={progress.data!.nodes}
          chapterMastery={Object.fromEntries(progress.data!.chapters.map((c) => [c.id, c.mastery]))}
          highlight={filter}
        />
      )}

      {ready &&
        view === "lista" &&
        tree.data!.map((ch, i) => {
          const chMastery = progress.data!.chapters.find((c) => c.id === ch.id)?.mastery ?? 0;
          const chNodes = ch.sections.flatMap((s) => s.nodes);
          const done = chNodes.filter((n) => progress.data!.nodes[n.id]?.state === "concluido").length;
          const isOpen = open[ch.id] ?? true;
          if (filter && !chNodes.some((n) => matches(n.id))) return null;
          return (
            <section
              key={ch.id}
              id={`trilha-${ch.id}`}
              aria-labelledby={`cap-${ch.id}`}
              className="m-rise scroll-mt-36 overflow-hidden rounded-3xl border border-line/70 bg-surface shadow-card"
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
                  {ch.sections
                    .filter((sec) => sec.nodes.some((n) => matches(n.id)))
                    .map((sec) => (
                    <div key={sec.id}>
                      <h3 className="mb-3 text-sm font-semibold text-ink-muted">
                        {sec.title}
                        {sec.campo && <span className="font-normal"> · campo {sec.campo}</span>}
                      </h3>
                      <ol className="relative">
                        {sec.nodes.filter((n) => matches(n.id)).map((n, i, shown) => {
                          const p = progress.data!.nodes[n.id];
                          const cross = n.prerequisites.filter((pre) => pre.cross_chapter);
                          const last = i === shown.length - 1;
                          return (
                            <li key={n.id} className="relative flex gap-4 pb-2">
                              {/* Linha que liga uma habilidade à seguinte. */}
                              {!last && <span aria-hidden className="absolute left-[13px] top-8 h-[calc(100%-1.5rem)] w-0.5 rounded-full bg-line" />}
                              <div className="pt-3">
                                <StateDot state={p.state} />
                              </div>
                              {/* Card inteiro leva à habilidade (link esticado); "Revisar" é um link à parte, por cima. */}
                              <div
                                className={`m-lift relative min-w-0 flex-1 rounded-2xl border p-3 transition-colors hover:bg-raised/70 ${
                                  p.state === "bloqueado" ? "opacity-75" : ""
                                } ${p.state === "concluido_enfraquecendo" ? "border-[#fab219]/50 bg-[#fab219]/5" : "border-transparent"}`}
                              >
                                <div className="flex flex-wrap items-start justify-between gap-x-3 gap-y-1">
                                  <Link to={`/aluno/no/${n.id}`} className="font-medium text-ink after:absolute after:inset-0 after:rounded-2xl">
                                    {n.title}
                                  </Link>
                                  <span className="flex shrink-0 items-center gap-2">
                                    {p.state === "concluido_enfraquecendo" && (
                                      <Link
                                        to={`/aluno/estudar?no=${n.id}`}
                                        className="m-press relative z-10 rounded-full bg-[#fab219] px-3 py-1 text-xs font-bold text-[#1c1406] hover:brightness-95"
                                      >
                                        <span aria-hidden>↺ </span>Revisar
                                      </Link>
                                    )}
                                    <span className="text-sm font-semibold tabular-nums text-ink">{pct(p.mastery)}</span>
                                  </span>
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
                              </div>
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
