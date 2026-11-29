import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { useAuth } from "../../auth";
import { Card, CodeBadge, ErrorBox, MasteryBar, Spinner, StateChip, stateInfo } from "../../components/ui";
import { DISCIPLINES, pct, useApi } from "../../hooks";
import type { Progress, TreeChapter } from "../../types";

/** Grafo da disciplina exibido como árvores aninhadas: Capítulo > Seção > Nó. */
export default function Trilhas() {
  const { disciplina = "matematica" } = useParams();
  const navigate = useNavigate();
  const { me } = useAuth();
  const tree = useApi<TreeChapter[]>(`/api/grafo/${disciplina}/arvore`);
  const progress = useApi<Progress>(`/api/alunos/${me!.user.id}/progresso`);
  const [open, setOpen] = useState<Record<string, boolean>>({});

  return (
    <div className="space-y-4">
      <div className="flex gap-1 rounded-xl bg-slate-200/70 p-1">
        {DISCIPLINES.map((d) => (
          <button
            key={d.id}
            onClick={() => navigate(`/aluno/trilhas/${d.id}`)}
            className={`flex-1 rounded-lg py-2 text-sm font-semibold ${
              d.id === disciplina ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
            }`}
          >
            {d.title}
          </button>
        ))}
      </div>

      {(tree.loading || progress.loading) && <Spinner />}
      {(tree.error || progress.error) && <ErrorBox message={(tree.error ?? progress.error)!.message} />}

      {tree.data &&
        progress.data &&
        tree.data.map((ch) => {
          const chMastery = progress.data!.chapters.find((c) => c.id === ch.id)?.mastery ?? 0;
          const isOpen = open[ch.id] ?? true;
          return (
            <Card key={ch.id} className="p-0">
              <button
                className="flex w-full items-center justify-between gap-3 p-4 text-left"
                onClick={() => setOpen({ ...open, [ch.id]: !isOpen })}
                aria-expanded={isOpen}
              >
                <div className="min-w-0 flex-1">
                  <div className="font-semibold text-slate-900">{ch.title}</div>
                  <div className="mt-1.5 flex items-center gap-2">
                    <MasteryBar value={chMastery} thresholds={false} height={6} />
                    <span className="w-10 shrink-0 text-right text-xs tabular-nums text-slate-600">{pct(chMastery)}</span>
                  </div>
                </div>
                <span className="text-slate-400">{isOpen ? "▾" : "▸"}</span>
              </button>
              {isOpen && (
                <div className="space-y-3 border-t border-slate-100 px-4 pb-4 pt-3">
                  {ch.sections.map((sec) => (
                    <div key={sec.id}>
                      <div className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
                        {sec.title}
                        {sec.campo && <span className="font-normal normal-case"> · campo {sec.campo}</span>}
                      </div>
                      <ul className="space-y-1.5">
                        {sec.nodes.map((n) => {
                          const p = progress.data!.nodes[n.id];
                          const cross = n.prerequisites.filter((pre) => pre.cross_chapter);
                          return (
                            <li key={n.id}>
                              <Link
                                to={`/aluno/no/${n.id}`}
                                className="block rounded-xl border border-slate-200 p-3 hover:border-[#2a78d6]"
                                style={{ borderLeft: `4px solid ${stateInfo(p.state).dot}` }}
                              >
                                <div className="flex items-start justify-between gap-2">
                                  <div className="min-w-0">
                                    <div className="text-sm font-medium text-slate-900">{n.title}</div>
                                    <div className="mt-0.5 flex flex-wrap items-center gap-1.5">
                                      <CodeBadge code={n.id} />
                                      <span className="text-[11px] text-slate-500">
                                        {n.grade === n.grade_max ? `${n.grade}º ano` : `${n.grade}º–${n.grade_max}º ano`}
                                      </span>
                                      {p.provisional && (
                                        <span className="text-[11px] text-slate-500">· provisório (nivelamento)</span>
                                      )}
                                    </div>
                                  </div>
                                  <StateChip state={p.state} small />
                                </div>
                                <div className="mt-2 flex items-center gap-2">
                                  <MasteryBar value={p.mastery} height={6} />
                                  <span className="w-10 shrink-0 text-right text-xs tabular-nums text-slate-600">
                                    {pct(p.mastery)}
                                  </span>
                                </div>
                                {cross.length > 0 && (
                                  <div className="mt-1.5 text-[11px] text-slate-500">
                                    ↗ também depende de:{" "}
                                    {cross.map((c) => `${c.title} (${c.chapter})`).join(", ")}
                                  </div>
                                )}
                              </Link>
                            </li>
                          );
                        })}
                      </ul>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          );
        })}
      <p className="text-center text-xs text-slate-400">
        {disciplina === "lingua_portuguesa" &&
          "Organização de Língua Portuguesa em capítulos é uma proposta ainda em validação por educadores."}
      </p>
    </div>
  );
}
