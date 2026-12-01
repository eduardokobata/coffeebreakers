import { useEffect, useRef, useState, type CSSProperties } from "react";
import { Link } from "react-router-dom";

import { pct } from "../hooks";
import type { GraphNode, NodeProgress, NodeState, TreeChapter } from "../types";
import { Button, stateInfo } from "./ui";

/** Altura (px) de cada linha do caminho: nó ou rótulo de seção. */
const NODE_ROW = 104;
const SECTION_ROW = 60;
const TOP_PAD = 28;
/** Deslocamento lateral em zigue-zague, em fração da meia-largura útil. */
const WAVE = [0, 0.55, 0.9, 0.55, 0, -0.55, -0.9, -0.55];
const AMPLITUDE = 30; // % da largura a partir do centro

const isDone = (s: NodeState) => s === "concluido" || s === "concluido_enfraquecendo";
const isActive = (s: NodeState) => s === "em_andamento" || s === "em_remediacao";

type Row =
  | { kind: "section"; id: string; title: string; y: number }
  | { kind: "node"; node: GraphNode; p: NodeProgress; x: number; y: number };

function layout(ch: TreeChapter, progress: Record<string, NodeProgress>) {
  const rows: Row[] = [];
  let y = TOP_PAD;
  let k = 0;
  ch.sections.forEach((sec, si) => {
    // A primeira seção já tem o cabeçalho do capítulo em cima; as outras ganham um marco no caminho.
    if (si > 0 || ch.sections.length > 1) {
      rows.push({ kind: "section", id: sec.id, title: sec.title, y: y + SECTION_ROW / 2 });
      y += SECTION_ROW;
    }
    sec.nodes.forEach((n) => {
      const p = progress[n.id] ?? { mastery: 0, state: "bloqueado", provisional: false, confidence: "baixa", attempts: 0 };
      rows.push({ kind: "node", node: n, p, x: 50 + WAVE[k % WAVE.length] * AMPLITUDE, y: y + NODE_ROW / 2 });
      y += NODE_ROW;
      k += 1;
    });
  });
  return { rows, height: y + 8 };
}

/** Anel de domínio em volta do botão: mostra quanto falta até 80% (e além). */
function MasteryRing({ value, color, size }: { value: number; color: string; size: number }) {
  const r = size / 2 - 3;
  const c = 2 * Math.PI * r;
  const v = Math.max(0, Math.min(1, value));
  return (
    <svg aria-hidden width={size} height={size} className="absolute inset-0 -rotate-90">
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgb(var(--color-line))" strokeWidth={5} />
      {v > 0 && (
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={color}
          strokeWidth={5}
          strokeLinecap="round"
          strokeDasharray={`${c * v} ${c}`}
          style={{ transition: "stroke-dasharray 600ms var(--ease-enter)" }}
        />
      )}
    </svg>
  );
}

function NodeBubble({
  row,
  here,
  open,
  dim,
  onToggle,
}: {
  row: Extract<Row, { kind: "node" }>;
  here: boolean;
  open: boolean;
  dim: boolean;
  onToggle: () => void;
}) {
  const { node, p } = row;
  const s = stateInfo(p.state);
  const locked = p.state === "bloqueado";
  const review = p.state === "concluido_enfraquecendo";
  const RING = 84;
  return (
    <div
      data-here={here || undefined}
      className={`absolute -translate-x-1/2 -translate-y-1/2 transition-opacity duration-200 ${dim ? "opacity-25" : ""}`}
      style={{ left: `${row.x}%`, top: row.y, width: RING, height: RING }}
    >
      {here && !open && (
        <span className="m-trail-here pointer-events-none absolute -top-9 left-1/2 whitespace-nowrap rounded-xl border border-line bg-surface px-3 py-1 text-xs font-bold uppercase tracking-wide text-primary-ink shadow-card">
          {p.attempts > 0 ? "Continuar" : "Começar"}
          <span aria-hidden className="absolute -bottom-[5px] left-1/2 h-2.5 w-2.5 -translate-x-1/2 rotate-45 border-b border-r border-line bg-surface" />
        </span>
      )}
      <MasteryRing value={p.mastery} color={locked ? "rgb(var(--color-line))" : s.dot} size={RING} />
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        aria-label={`${node.title}: ${s.label}, domínio ${pct(p.mastery)}`}
        className={`m-trail-node absolute left-1/2 top-1/2 grid h-[62px] w-[62px] -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full text-xl font-bold ${
          here ? "m-trail-pulse" : ""
        } ${open ? "ring-4 ring-primary/30" : ""}`}
        style={
          {
            "--node": locked ? "rgb(var(--color-raised))" : s.dot,
            color: locked ? "rgb(var(--color-ink-muted))" : review ? "#1c1406" : "#fff",
          } as CSSProperties
        }
      >
        <span aria-hidden>{s.icon}</span>
      </button>
      {review && (
        <span className="pointer-events-none absolute -bottom-1 left-1/2 -translate-x-1/2 whitespace-nowrap rounded-full bg-[#fab219] px-2 py-px text-[0.625rem] font-bold uppercase tracking-wide text-[#1c1406] shadow-sm">
          Revisar
        </span>
      )}
      {p.state === "concluido" && p.provisional && (
        <span className="pointer-events-none absolute -bottom-1 left-1/2 -translate-x-1/2 whitespace-nowrap rounded-full border border-line bg-surface px-2 py-px text-[0.625rem] font-semibold text-ink-muted">
          provisório
        </span>
      )}
    </div>
  );
}

/** Cartão que abre embaixo do nó escolhido, com o que dá para fazer nele. */
function NodePopover({ row, onClose }: { row: Extract<Row, { kind: "node" }>; onClose: () => void }) {
  const { node, p } = row;
  const s = stateInfo(p.state);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    ref.current?.focus({ preventScroll: true });
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const action =
    p.state === "bloqueado"
      ? null
      : p.state === "concluido_enfraquecendo"
        ? "Revisar agora"
        : p.state === "concluido"
          ? "Praticar de novo"
          : p.state === "em_remediacao"
            ? "Fazer reforço"
            : p.attempts > 0
              ? "Continuar"
              : "Começar";

  const cross = node.prerequisites.filter((pre) => pre.cross_chapter);
  // O cartão fica centrado na coluna; a setinha (fora dele) aponta para o nó.
  return (
    <>
    <span
      aria-hidden
      className="absolute z-30 h-3 w-3 -translate-x-1/2 rotate-45 border-l border-t border-line bg-surface"
      style={{ left: `${row.x}%`, top: row.y + 54 }}
    />
    {/* Centraliza pelo flex: o transform fica livre para a animação de entrada. */}
    <div className="pointer-events-none absolute inset-x-0 z-20 flex justify-center px-2" style={{ top: row.y + 60 }}>
    <div
      ref={ref}
      tabIndex={-1}
      role="dialog"
      aria-label={node.title}
      className="m-drop pointer-events-auto w-full max-w-xs rounded-2xl border border-line bg-surface p-4 shadow-card outline-none"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-semibold" style={{ color: p.state === "bloqueado" ? "rgb(var(--color-ink-muted))" : undefined }}>
            <span className="inline-flex items-center gap-1 rounded-full px-2 py-0.5" style={{ background: `${s.dot}22` }}>
              <span aria-hidden>{s.icon}</span>
              <span className="text-ink">{s.label}</span>
            </span>
          </p>
          <h3 className="mt-2 font-semibold leading-snug text-ink">{node.title}</h3>
        </div>
        <span className="shrink-0 text-lg font-semibold tabular-nums text-ink">{pct(p.mastery)}</span>
      </div>
      <p className="mt-1 text-xs text-ink-muted">
        {node.id} · {node.grade === node.grade_max ? `${node.grade}º ano` : `${node.grade}º–${node.grade_max}º ano`}
      </p>
      {p.state === "concluido_enfraquecendo" && (
        <p className="mt-2 text-sm text-ink-muted">Você já concluiu, mas faz tempo: uma revisão rápida segura o que aprendeu.</p>
      )}
      {p.state === "bloqueado" && (
        <p className="mt-2 text-sm text-ink-muted">Abre quando as bases dela chegarem a 80% de domínio.</p>
      )}
      {cross.length > 0 && (
        <p className="mt-2 text-xs text-ink-muted">
          <span aria-hidden>↗ </span>Também depende de {cross.map((c) => c.title).join(", ")}
        </p>
      )}
      <div className="mt-3 flex gap-2">
        {action && (
          <Link to={`/aluno/estudar?no=${node.id}`} className="flex-1">
            <Button className="w-full">{action}</Button>
          </Link>
        )}
        <Link
          to={`/aluno/no/${node.id}`}
          className={`m-press grid place-items-center rounded-xl border border-line px-3 text-sm font-semibold text-ink hover:bg-raised ${
            action ? "" : "flex-1 py-2"
          }`}
        >
          {action ? "Detalhes" : "Ver bases"}
        </Link>
      </div>
    </div>
    </div>
    </>
  );
}

/** Um capítulo desenhado como caminho sinuoso, com cada habilidade como um ponto de parada. */
function ChapterPath({
  chapter,
  index,
  progress,
  mastery,
  hereId,
  openId,
  setOpenId,
  highlight,
}: {
  chapter: TreeChapter;
  index: number;
  progress: Record<string, NodeProgress>;
  mastery: number;
  highlight: NodeState | null;
  hereId: string | null;
  openId: string | null;
  setOpenId: (id: string | null) => void;
}) {
  const { rows, height } = layout(chapter, progress);
  const nodeRows = rows.filter((r): r is Extract<Row, { kind: "node" }> => r.kind === "node");
  const done = nodeRows.filter((r) => isDone(r.p.state)).length;
  const review = nodeRows.filter((r) => r.p.state === "concluido_enfraquecendo").length;
  const allDone = done === nodeRows.length && nodeRows.length > 0;
  const opened = nodeRows.find((r) => r.node.id === openId);

  return (
    <section id={`trilha-${chapter.id}`} aria-labelledby={`mapa-${chapter.id}`} className="m-rise scroll-mt-36" style={{ "--d": `${80 + Math.min(index, 5) * 60}ms` } as CSSProperties}>
      <header
        className={`relative overflow-hidden rounded-3xl p-5 shadow-card sm:p-6 ${allDone ? "bg-[#0ca30c] text-white" : "bg-primary text-white"}`}
      >
        <p className="text-xs font-semibold uppercase tracking-wider text-white/80">Capítulo {index + 1}</p>
        <h2 id={`mapa-${chapter.id}`} className="mt-1 text-lg font-semibold sm:text-xl">
          {chapter.title}
        </h2>
        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-white/90">
          <span>
            <span className="font-semibold tabular-nums text-white">{done}</span> de {nodeRows.length} concluídas
          </span>
          {review > 0 && (
            <span className="inline-flex items-center gap-1 rounded-full bg-[#fab219] px-2 py-0.5 text-xs font-bold text-[#1c1406]">
              ↺ {review} para revisar
            </span>
          )}
          <span className="ml-auto font-semibold tabular-nums text-white">{pct(mastery)} de domínio</span>
        </div>
        <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/25" aria-hidden>
          <div className="h-full rounded-full bg-white" style={{ width: `${nodeRows.length ? (done / nodeRows.length) * 100 : 0}%` }} />
        </div>
      </header>

      <div className="relative mx-auto max-w-md" style={{ height }}>
        {/* Caminho: cheio onde já passou, tracejado onde ainda falta. */}
        <svg aria-hidden className="absolute inset-0 h-full w-full" viewBox={`0 0 100 ${height}`} preserveAspectRatio="none">
          {nodeRows.slice(1).map((b, i) => {
            const a = nodeRows[i];
            const midY = (a.y + b.y) / 2;
            const d = `M ${a.x} ${a.y} C ${a.x} ${midY}, ${b.x} ${midY}, ${b.x} ${b.y}`;
            const walked = isDone(a.p.state) && b.p.state !== "bloqueado";
            return (
              <path
                key={b.node.id}
                d={d}
                fill="none"
                stroke={walked ? stateInfo("concluido").dot : "rgb(var(--color-line))"}
                strokeOpacity={walked ? 0.55 : 1}
                strokeWidth={walked ? 10 : 8}
                strokeLinecap="round"
                strokeDasharray={walked ? undefined : "0.1 16"}
                vectorEffect="non-scaling-stroke"
              />
            );
          })}
        </svg>

        {rows.map((r) =>
          r.kind === "section" ? (
            <div key={r.id} className="absolute left-0 right-0 flex -translate-y-1/2 items-center gap-3 px-2" style={{ top: r.y }}>
              <span className="h-px flex-1 bg-line" />
              <span className="max-w-[70%] truncate rounded-full border border-line bg-canvas px-3 py-1 text-xs font-semibold text-ink-muted">
                {r.title}
              </span>
              <span className="h-px flex-1 bg-line" />
            </div>
          ) : (
            <NodeBubble
              key={r.node.id}
              row={r}
              here={r.node.id === hereId}
              open={r.node.id === openId}
              dim={highlight !== null && r.p.state !== highlight}
              onToggle={() => setOpenId(openId === r.node.id ? null : r.node.id)}
            />
          ),
        )}

        {opened && <NodePopover row={opened} onClose={() => setOpenId(null)} />}
      </div>
    </section>
  );
}

/**
 * Trilha em formato de mapa: todos os capítulos, um embaixo do outro, cada um como um caminho
 * sinuoso de habilidades. Concluídas em verde, "concluídas · revisar" em âmbar com selo, a atual
 * pulsando e as bloqueadas em cinza. Tocar num nó abre o cartão com a ação daquele nó.
 */
export function TrailMap({
  tree,
  progress,
  chapterMastery,
  highlight = null,
}: {
  tree: TreeChapter[];
  progress: Record<string, NodeProgress>;
  chapterMastery: Record<string, number>;
  /** Estado escolhido na legenda: os demais nós ficam apagados. */
  highlight?: NodeState | null;
}) {
  const [openId, setOpenId] = useState<string | null>(null);
  const all = tree.flatMap((ch) => ch.sections.flatMap((s) => s.nodes));
  const hereId = (all.find((n) => isActive(progress[n.id]?.state)) ?? all.find((n) => progress[n.id]?.state === "concluido_enfraquecendo"))?.id ?? null;
  const rootRef = useRef<HTMLDivElement>(null);

  // Ao abrir o mapa, rola até onde o aluno parou.
  useEffect(() => {
    if (!hereId) return;
    const el = rootRef.current?.querySelector<HTMLElement>(`[data-here="true"]`);
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches || document.documentElement.dataset.motion === "reduzido";
    el?.scrollIntoView({ block: "center", behavior: reduce ? "auto" : "smooth" });
    // Só na primeira vez que o mapa aparece para esta disciplina.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tree]);

  // Clicar fora fecha o cartão aberto.
  useEffect(() => {
    if (!openId) return;
    const close = (e: MouseEvent) => {
      const t = e.target as HTMLElement;
      if (!t.closest("[role=dialog]") && !t.closest(".m-trail-node")) setOpenId(null);
    };
    document.addEventListener("click", close);
    return () => document.removeEventListener("click", close);
  }, [openId]);

  return (
    <div ref={rootRef} className="space-y-4">
      {tree.map((ch, i) => (
        <ChapterPath
          key={ch.id}
          chapter={ch}
          index={i}
          progress={progress}
          mastery={chapterMastery[ch.id] ?? 0}
          hereId={hereId}
          openId={openId}
          setOpenId={setOpenId}
          highlight={highlight}
        />
      ))}
    </div>
  );
}
