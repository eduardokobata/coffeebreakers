import { Link, useParams } from "react-router-dom";

import { ReportCard } from "../../components/ReportCard";
import { StudentOverview } from "../../components/StudentOverview";
import { IconChevron } from "../../components/icons";
import { AvatarStack } from "../../components/Marco";
import { Button, Card, ErrorBox, PageHeader, Spinner } from "../../components/ui";
import { useApi } from "../../hooks";
import type { SchoolClassInfo } from "../../types";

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
