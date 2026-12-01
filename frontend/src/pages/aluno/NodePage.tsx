import { Link, useParams } from "react-router-dom";

import { ContentBody, ExplanationCard } from "../../components/content";
import { BackLink, Button, Card, CodeBadge, ErrorBox, MasteryBar, Spinner, StateChip } from "../../components/ui";
import { pct, useApi } from "../../hooks";
import type { NodePage as NodePageData } from "../../types";

export default function NodePage() {
  const { id } = useParams();
  const { data, error, loading } = useApi<NodePageData>(`/api/estudo/nos/${id}`);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro ao carregar"} />;

  return (
    <div className="space-y-4">
      <BackLink to={`/aluno/trilhas/${data.chapter_id.startsWith("LP") ? "lingua_portuguesa" : "matematica"}`}>
        Trilha · {data.chapter}
      </BackLink>
      <Card className="p-5 sm:p-6">
        <div className="flex flex-wrap items-center gap-2">
          <StateChip state={data.state} />
          <CodeBadge code={data.id} />
        </div>
        <h1 className="mt-3 text-2xl font-semibold text-ink">{data.title}</h1>
        <p className="mt-1 text-ink-muted">{data.description}</p>
        <div className="mt-5">
          <div className="mb-1.5 flex items-baseline justify-between text-sm text-ink-muted">
            <span>Seu domínio</span>
            <span className="text-lg font-semibold tabular-nums text-ink">{pct(data.mastery)}</span>
          </div>
          <MasteryBar value={data.mastery} height={10} />
          <p className="mt-1.5 text-xs text-ink-muted">
            Com 80% a habilidade fica concluída · abaixo de 50% o Marco sugere reforço
            {data.provisional && " · concluído provisoriamente pelo nivelamento: as aulas confirmam"}
            {data.confidence === "baixa" && !data.provisional && " · estimativa inicial, ainda sendo ajustada"}
          </p>
        </div>
        <div className="mt-5">
          {data.can_practice ? (
            <Link to={`/aluno/estudar?no=${data.id}`} className="block">
              <Button className="w-full py-3">Praticar esta habilidade</Button>
            </Link>
          ) : (
            <p className="rounded-xl bg-raised p-3 text-sm text-ink-muted">
              🔒 Esta habilidade abre quando as bases abaixo chegarem a 80%.
            </p>
          )}
        </div>
      </Card>

      <Card className="p-5 sm:p-6">
        <h2 className="section-mark mb-3 text-lg font-semibold text-ink">Explicação</h2>
        <ExplanationCard nodeId={data.id} initial={data.explanation} />
      </Card>

      {data.example && (
        <Card className="p-5 sm:p-6">
          <h2 className="section-mark mb-3 text-lg font-semibold text-ink">Exemplo resolvido</h2>
          <ContentBody item={data.example} />
        </Card>
      )}

      {data.prerequisite_status.length > 0 && (
        <Card className="p-5 sm:p-6">
          <h2 className="section-mark text-lg font-semibold text-ink">Bases desta habilidade</h2>
          <p className="mb-3 mt-1 text-sm text-ink-muted">O que ajuda a entender esta habilidade. Toque numa base para estudá-la.</p>
          <ul className="space-y-2">
            {data.prerequisite_status.map((p) => {
              const cross = p.chapter !== data.chapter;
              return (
                <li key={p.id}>
                  <Link to={`/aluno/no/${p.id}`} className="m-lift block rounded-xl border border-line/70 bg-surface p-3">
                    <div className="flex items-center justify-between gap-2">
                      <div>
                        <div className="text-sm font-medium text-ink">{p.title}</div>
                        <div className="text-xs text-ink-muted">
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
