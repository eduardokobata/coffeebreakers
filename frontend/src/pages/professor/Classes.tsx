import { Link, useParams } from "react-router-dom";

import { download } from "../../api";
import { MasteryHeatmap } from "../../components/Heatmap";
import { ReportCard } from "../../components/ReportCard";
import { StudentOverview } from "../../components/StudentOverview";
import { IconChevron } from "../../components/icons";
import { AvatarStack, Chispas, StudentAvatar } from "../../components/Marco";
import { Badge, BarFill, Button, Card, CodeBadge, ErrorBox, PageHeader, Spinner } from "../../components/ui";
import { useApi } from "../../hooks";
import type { ClassDashboard, SchoolClassInfo } from "../../types";

function lastActivity(days: number | null): { text: string; late: boolean } {
  if (days === null) return { text: "Ainda não estudou", late: true };
  if (days === 0) return { text: "Hoje", late: false };
  if (days === 1) return { text: "Ontem", late: false };
  return { text: `Há ${days} dias`, late: days >= 7 };
}

export function TeacherClasses() {
  const { data, error, loading } = useApi<SchoolClassInfo[]>("/api/professor/turmas");
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message="Não foi possível carregar suas turmas." />;
  return (
    <div className="space-y-6">
      <PageHeader
        title="Minhas turmas"
        description="Abra uma turma para ver as lacunas, os alunos e as tarefas."
        action={
          <Link to="/professor/tarefas/nova">
            <Button>Criar tarefa de casa</Button>
          </Link>
        }
      />
      {data.length === 0 && (
        <p className="rounded-2xl border border-dashed border-line px-5 py-8 text-center text-ink-muted">
          Nenhuma turma atribuída a você ainda. A equipe da escola define o professor de cada turma.
        </p>
      )}
      <ul className="grid gap-4 sm:grid-cols-2">
        {data.map((c) => (
          <li key={c.id}>
            <Link to={`/professor/turmas/${c.id}`} className="group block h-full">
              <Card className="h-full p-5">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-xl font-semibold text-ink">{c.name}</h2>
                    <p className="text-sm text-ink-muted">
                      {c.grade}º ano · {c.members.length} {c.members.length === 1 ? "aluno" : "alunos"}
                    </p>
                  </div>
                  <IconChevron size={20} className="mt-1 text-ink-muted transition-transform group-hover:translate-x-0.5" />
                </div>
                <div className="mt-4">
                  {c.members.length ? (
                    <AvatarStack people={c.members} max={7} size={32} />
                  ) : (
                    <span className="text-sm text-ink-muted">Ainda sem alunos</span>
                  )}
                </div>
              </Card>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function ClassPanel() {
  const { id } = useParams();
  const { data, error, loading } = useApi<ClassDashboard>(`/api/professor/turmas/${id}/painel`);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message="Não foi possível carregar o painel da turma." />;

  const inReview = data.students.filter((s) => s.open_review);
  const away = data.students.filter((s) => lastActivity(s.days_since_last_activity).late);

  return (
    <div className="space-y-6">
      <Link to="/professor" className="inline-flex items-center gap-1 text-sm font-medium text-primary-ink hover:underline">
        <IconChevron size={14} className="rotate-180" /> Turmas
      </Link>

      <div className="m-rise">
        <PageHeader
          title={`Turma ${data.class.name}`}
          description={`${data.class.grade}º ano · ${data.class.consented} ${data.class.consented === 1 ? "aluno autorizado" : "alunos autorizados"}`}
          action={
            <div className="flex flex-wrap gap-2">
              <Link to="/professor/tarefas/nova">
                <Button>Nova tarefa</Button>
              </Link>
              <Button variant="secondary" onClick={() => download(`/api/professor/turmas/${data.class.id}/relatorio.pdf`, "turma.pdf")}>
                Baixar relatório (PDF)
              </Button>
            </div>
          }
        />
        {(inReview.length > 0 || away.length > 0) && (
          <ul className="mt-4 flex flex-wrap gap-2 text-sm" aria-label="Para acompanhar">
            {inReview.length > 0 && (
              <li className="rounded-full border border-accent/30 bg-accent-soft px-3 py-1.5 font-medium text-accent-ink">
                {inReview.length} em revisão de base
              </li>
            )}
            {away.length > 0 && (
              <li className="rounded-full border border-line px-3 py-1.5 text-ink-muted">
                {away.length} sem estudar há uma semana ou mais
              </li>
            )}
          </ul>
        )}
      </div>

      <section aria-labelledby="lacunas" className="m-rise">
        <h2 id="lacunas" className="mb-3 text-lg font-semibold text-ink">
          Lacunas em destaque
        </h2>
        {data.gaps.length === 0 ? (
          <Card>
            <p className="text-ink-muted">Nenhuma lacuna recorrente nos últimos 30 dias.</p>
          </Card>
        ) : (
          <ul className="grid gap-3 lg:grid-cols-2">
            {data.gaps.map((g) => (
              <li key={g.node_id}>
                <Card tone={g.count > 1 ? "warm" : "plain"} className="flex h-full flex-col gap-3 p-5">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="font-semibold text-ink">{g.title}</div>
                      <div className="text-xs text-ink-muted">
                        <CodeBadge code={g.node_id} /> {g.chapter}
                      </div>
                    </div>
                    <span className="shrink-0 rounded-full bg-surface px-2.5 py-0.5 text-sm font-semibold tabular-nums text-ink shadow-card">
                      {g.count} {g.count === 1 ? "aluno" : "alunos"}
                    </span>
                  </div>
                  <div className="mt-auto flex flex-wrap items-center gap-x-3 gap-y-2">
                    <AvatarStack people={g.people ?? []} max={6} size={28} />
                    <span className="min-w-0 text-sm text-ink-muted">{g.students.join(", ")}</span>
                  </div>
                  <p className="text-xs text-ink-muted">
                    {g.in_remediation} em reforço · {g.from_diagnosis} {g.from_diagnosis === 1 ? "apontado" : "apontados"} pelo diagnóstico
                  </p>
                </Card>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="alunos" className="m-rise">
        <h2 id="alunos" className="mb-3 text-lg font-semibold text-ink">
          Alunos
        </h2>
        <div className="overflow-hidden rounded-2xl border border-line/70 bg-surface shadow-card">
          <table className="w-full text-sm">
            <thead className="hidden sm:table-header-group">
              <tr className="border-b border-line/70 text-left text-xs text-ink-muted">
                <th className="px-4 py-3 font-medium">Aluno</th>
                <th className="px-4 py-3 text-right font-medium">Concluídas</th>
                <th className="px-4 py-3 text-right font-medium">Em reforço</th>
                <th className="px-4 py-3 font-medium">Revisão</th>
                <th className="px-4 py-3 font-medium">Última atividade</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line/70">
              {data.students.map((s) => {
                const last = lastActivity(s.days_since_last_activity);
                return (
                  <tr key={s.id} className="group flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3 transition-colors hover:bg-raised/60 sm:table-row sm:p-0">
                    <td className="w-full sm:w-auto sm:px-4 sm:py-3">
                      <Link to={`/professor/alunos/${s.id}`} className="flex items-center gap-3">
                        <StudentAvatar value={s.avatar} size={40} />
                        <span className="min-w-0">
                          <span className="block font-medium text-ink group-hover:text-primary-ink">{s.name}</span>
                          <span className="block text-xs text-ink-muted">
                            <Chispas value={s.xp} />
                          </span>
                        </span>
                      </Link>
                    </td>
                    <td className="text-ink-muted sm:px-4 sm:py-3 sm:text-right">
                      <span className="font-semibold tabular-nums text-ink">{s.completed_nodes}</span>
                      <span className="sm:hidden"> concluídas</span>
                    </td>
                    <td className="text-ink-muted sm:px-4 sm:py-3 sm:text-right">
                      <span className={`font-semibold tabular-nums ${s.remediation_nodes ? "text-accent-ink" : "text-ink"}`}>{s.remediation_nodes}</span>
                      <span className="sm:hidden"> em reforço</span>
                    </td>
                    <td className="sm:px-4 sm:py-3">
                      {s.open_review ? <Badge tone="accent">Em andamento</Badge> : <span className="hidden text-ink-muted sm:inline">—</span>}
                    </td>
                    <td className={`sm:px-4 sm:py-3 ${last.late ? "font-medium text-accent-ink" : "text-ink-muted"}`}>{last.text}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      <section aria-labelledby="mapa" className="m-rise">
        <h2 id="mapa" className="mb-1 text-lg font-semibold text-ink">
          Domínio por aluno e capítulo
        </h2>
        <p className="mb-3 text-sm text-ink-muted">Cada célula é o domínio do aluno no capítulo, em porcentagem.</p>
        <Card className="p-3 sm:p-4">
          <MasteryHeatmap data={data} studentLink={(sid) => `/professor/alunos/${sid}`} />
        </Card>
      </section>

      <section aria-labelledby="tarefas-turma" className="m-rise">
        <div className="mb-3 flex items-center justify-between gap-3">
          <h2 id="tarefas-turma" className="text-lg font-semibold text-ink">
            Tarefas da turma
          </h2>
          <Link to="/professor/tarefas" className="text-sm font-semibold text-primary-ink hover:underline">
            Ver todas
          </Link>
        </div>
        {data.homeworks.length === 0 ? (
          <Card>
            <p className="text-ink-muted">Nenhuma tarefa para esta turma ainda.</p>
          </Card>
        ) : (
          <ul className="grid gap-3 lg:grid-cols-2">
            {data.homeworks.map((h) => (
              <li key={h.id}>
                <Link to={`/professor/tarefas/${h.id}`} className="group block h-full">
                  <Card className="h-full p-5">
                    <div className="flex items-start justify-between gap-3">
                      <span className="font-semibold text-ink">{h.title}</span>
                      <span className="shrink-0 text-sm tabular-nums text-ink-muted">
                        {h.completed} de {h.targets}
                      </span>
                    </div>
                    <div className="mt-3 h-1.5 rounded-full bg-raised">
                      <BarFill value={h.targets ? h.completed / h.targets : 0} className="bg-accent" />
                    </div>
                    <p className="mt-2 text-xs text-ink-muted">
                      {h.completed} {h.completed === 1 ? "concluiu" : "concluíram"} · {h.started} {h.started === 1 ? "começou" : "começaram"}
                      {h.correct_rate !== null && ` · ${Math.round(h.correct_rate * 100)}% de acertos`}
                    </p>
                  </Card>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

export function TeacherStudent() {
  const { id } = useParams();
  return (
    <div className="space-y-3">
      <button onClick={() => history.back()} className="inline-flex items-center gap-1 text-sm font-medium text-primary-ink hover:underline">
        <IconChevron size={14} className="rotate-180" /> Voltar
      </button>
      <ReportCard studentId={id!} />
      <StudentOverview studentId={id!} audience="professor" />
    </div>
  );
}
