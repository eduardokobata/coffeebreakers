import { Link, useParams } from "react-router-dom";

import { ContentBody, ExplanationCard } from "../../components/content";
import { Button, Card, CodeBadge, ErrorBox, MasteryBar, Spinner, StateChip } from "../../components/ui";
import { pct, useApi } from "../../hooks";
import type { NodePage as NodePageData } from "../../types";

export default function NodePage() {
  const { id } = useParams();
  const { data, error, loading } = useApi<NodePageData>(`/api/estudo/nos/${id}`);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro ao carregar"} />;

  return (
    <div className="space-y-4">
      <Link to={`/aluno/trilhas/${data.chapter_id.startsWith("LP") ? "lingua_portuguesa" : "matematica"}`} className="text-sm text-primary-strong">
        ← {data.chapter}
      </Link>
      <Card>
        <div className="flex flex-wrap items-center gap-2">
          <CodeBadge code={data.id} />
          <StateChip state={data.state} />
        </div>
        <h1 className="mt-2 text-xl font-bold text-slate-900">{data.title}</h1>
        <p className="mt-1 text-sm text-slate-600">{data.description}</p>
        <div className="mt-4">
          <div className="mb-1 flex justify-between text-xs text-slate-600">
            <span>Seu domínio</span>
            <span className="tabular-nums">{pct(data.mastery)}</span>
          </div>
          <MasteryBar value={data.mastery} height={10} />
          <p className="mt-1 text-[0.6875rem] text-slate-500">
            80% conclui o nó · abaixo de 50% o app sugere reforço
            {data.provisional && " · concluído provisoriamente pelo nivelamento: as aulas confirmam"}
            {data.confidence === "baixa" && !data.provisional && " · estimativa inicial, ainda sendo ajustada"}
          </p>
        </div>
        <div className="mt-4">
          {data.can_practice ? (
            <Link to={`/aluno/estudar?no=${data.id}`}>
              <Button className="w-full">Praticar esta habilidade</Button>
            </Link>
          ) : (
            <p className="rounded-xl bg-slate-100 p-3 text-sm text-slate-700">
              🔒 Esta habilidade abre quando as bases abaixo chegarem a 80%.
            </p>
          )}
        </div>
      </Card>

      <Card>
        <h2 className="mb-3 font-semibold text-slate-900">Explicação</h2>
        <ExplanationCard nodeId={data.id} initial={data.explanation} />
      </Card>

      {data.example && (
        <Card>
          <h2 className="mb-3 font-semibold text-slate-900">Exemplo resolvido</h2>
          <ContentBody item={data.example} />
        </Card>
      )}

      {data.prerequisite_status.length > 0 && (
        <Card>
          <h2 className="mb-2 font-semibold text-slate-900">Bases desta habilidade</h2>
          <ul className="space-y-2">
            {data.prerequisite_status.map((p) => {
              const cross = p.chapter !== data.chapter;
              return (
                <li key={p.id}>
                  <Link to={`/aluno/no/${p.id}`} className="block rounded-xl border border-slate-200 p-3 hover:border-primary">
                    <div className="flex items-center justify-between gap-2">
                      <div>
                        <div className="text-sm font-medium text-slate-900">{p.title}</div>
                        <div className="text-[0.6875rem] text-slate-500">
                          {p.id} · {p.chapter}
                          {cross && " · de outro capítulo"}
                        </div>
                      </div>
                      <StateChip state={p.state} small />
                    </div>
                    <div className="mt-2">
                      <MasteryBar value={p.mastery} height={6} />
                    </div>
                  </Link>
                </li>
              );
            })}
          </ul>
        </Card>
      )}
    </div>
  );
}
