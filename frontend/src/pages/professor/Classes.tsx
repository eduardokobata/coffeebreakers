import { Link, useParams } from "react-router-dom";

import { download } from "../../api";
import { MasteryHeatmap } from "../../components/Heatmap";
import { ReportCard } from "../../components/ReportCard";
import { StudentOverview } from "../../components/StudentOverview";
import { Button, Card, ErrorBox, Spinner } from "../../components/ui";
import { useApi } from "../../hooks";
import type { ClassDashboard, SchoolClassInfo } from "../../types";

export function TeacherClasses() {
  const { data, error, loading } = useApi<SchoolClassInfo[]>("/api/professor/turmas");
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;
  return (
    <div className="space-y-3">
      <h1 className="text-xl font-bold">Minhas turmas</h1>
      {data.map((c) => (
        <Link key={c.id} to={`/professor/turmas/${c.id}`} className="block">
          <Card className="hover:border-[#2a78d6]">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-lg font-semibold">{c.name}</div>
                <div className="text-sm text-slate-600">
                  {c.members.length} de {c.max_size} alunos · {c.grade}º ano
                </div>
              </div>
              <span className="text-[#1c5cab]">Ver painel →</span>
            </div>
          </Card>
        </Link>
      ))}
      <Link to="/professor/tarefas/nova" className="block">
        <Card className="border-dashed text-center text-[#1c5cab] hover:border-[#2a78d6]">+ Criar tarefa de casa</Card>
      </Link>
    </div>
  );
}

export function ClassPanel() {
  const { id } = useParams();
  const { data, error, loading } = useApi<ClassDashboard>(`/api/professor/turmas/${id}/painel`);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;
  return (
    <div className="space-y-4">
      <Link to="/professor" className="text-sm text-[#1c5cab]">
        ← Turmas
      </Link>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h1 className="text-xl font-bold">Turma {data.class.name}</h1>
          <p className="text-sm text-slate-600">
            {data.class.consented} alunos com consentimento · máximo {data.class.max_size}
          </p>
        </div>
        <Button variant="secondary" onClick={() => download(`/api/professor/turmas/${data.class.id}/relatorio.pdf`, "turma.pdf")}>
          Baixar relatório (PDF)
        </Button>
      </div>

      <Card>
        <h2 className="mb-2 font-semibold">Lacunas da turma em destaque</h2>
        {data.gaps.length === 0 ? (
          <p className="text-sm text-slate-600">Nenhuma lacuna recorrente nos últimos 30 dias.</p>
        ) : (
          <ul className="space-y-2">
            {data.gaps.map((g) => (
              <li key={g.node_id} className="rounded-xl border border-slate-200 p-3">
                <div className="flex items-baseline justify-between gap-2">
                  <span className="font-medium text-slate-900">{g.title}</span>
                  <span className="shrink-0 text-sm font-semibold tabular-nums text-slate-800">
                    {g.count} {g.count === 1 ? "aluno" : "alunos"}
                  </span>
                </div>
                <div className="text-xs text-slate-500">
                  {g.node_id} · {g.chapter} · {g.from_diagnosis} pelo diagnóstico, {g.in_remediation} em reforço
                </div>
                <div className="mt-1 text-xs text-slate-600">{g.students.join(", ")}</div>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card>
        <h2 className="mb-2 font-semibold">Domínio por aluno e capítulo</h2>
        <MasteryHeatmap data={data} studentLink={(sid) => `/professor/alunos/${sid}`} />
      </Card>

      <Card>
        <h2 className="mb-2 font-semibold">Alunos</h2>
        <ul className="divide-y divide-slate-100">
          {data.students.map((s) => (
            <li key={s.id} className="flex flex-col gap-0.5 py-2 text-sm">
              <Link to={`/professor/alunos/${s.id}`} className="font-medium text-[#1c5cab] hover:underline">
                {s.name}
              </Link>
              <span className="text-xs text-slate-600">
                {s.completed_nodes} concluídas · {s.remediation_nodes} em reforço ·{" "}
                {s.days_since_last_activity === null ? "sem atividade" : `última aula há ${s.days_since_last_activity} d`}
              </span>
            </li>
          ))}
        </ul>
      </Card>

      <Card>
        <div className="mb-2 flex items-center justify-between">
          <h2 className="font-semibold">Tarefas da turma</h2>
          <Link to="/professor/tarefas/nova" className="text-sm text-[#1c5cab]">
            + Nova
          </Link>
        </div>
        {data.homeworks.length === 0 && <p className="text-sm text-slate-600">Nenhuma tarefa ainda.</p>}
        {data.homeworks.map((h) => (
          <Link key={h.id} to={`/professor/tarefas/${h.id}`} className="block rounded-xl border border-slate-200 p-3 hover:border-[#2a78d6]">
            <div className="font-medium">{h.title}</div>
            <div className="text-xs text-slate-600">
              {h.completed}/{h.targets} concluíram · {h.started} começaram
              {h.correct_rate !== null && ` · ${Math.round(h.correct_rate * 100)}% de acertos`}
            </div>
          </Link>
        ))}
      </Card>
    </div>
  );
}

export function TeacherStudent() {
  const { id } = useParams();
  return (
    <div className="space-y-3">
      <button onClick={() => history.back()} className="text-sm text-[#1c5cab]">
        ← Voltar
      </button>
      <ReportCard studentId={id!} />
      <StudentOverview studentId={id!} audience="professor" />
    </div>
  );
}
