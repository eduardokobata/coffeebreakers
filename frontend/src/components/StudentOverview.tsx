import { ChapterRadar, RpgBars } from "./charts";
import { StudentAvatar } from "./Marco";
import { ReviewStepper } from "./ReviewStepper";
import { Card, ErrorBox, Spinner } from "./ui";
import { DISCIPLINES, useApi } from "../hooks";
import type { Dashboard } from "../types";

/** Visão do progresso de um aluno para responsável e professor (mesmos dados, linguagem por público). */
export function StudentOverview({ studentId, audience }: { studentId: string; audience: "responsavel" | "professor" }) {
  const { data, error, loading } = useApi<Dashboard>(`/api/alunos/${studentId}/painel`);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro ao carregar"} />;
  const first = data.student.name.split(" ")[0];
  return (
    <div className="space-y-4">
      <Card>
        <div className="flex items-center gap-3">
          <StudentAvatar value={data.avatar} size={56} />
          <div>
            <h1 className="text-xl font-semibold text-ink">{data.student.name}</h1>
            <p className="text-sm text-ink-muted">
              {data.student.grade}º ano · nível {data.level.level} · {data.student.xp} Chispas · 🔥 {data.streak}{" "}
              {data.streak === 1 ? "dia seguido" : "dias seguidos"}
            </p>
          </div>
        </div>
        {data.student.placement_status !== "concluido" && (
          <p className="mt-3 rounded-xl bg-slate-100 p-3 text-sm text-slate-700">
            {first} ainda não fez o teste de nivelamento; o progresso aparece depois dele.
          </p>
        )}
      </Card>

      {data.review && (
        <Card className="border-orange-200 bg-orange-50/50">
          <h2 className="font-semibold text-slate-900">
            {audience === "responsavel" ? "Revisão de base em andamento" : "Diagnóstico / revisão em andamento"}
          </h2>
          <p className="mb-2 mt-1 text-sm text-slate-700">
            {audience === "responsavel" ? (
              <>
                O app percebeu que {first} ainda está firmando{" "}
                {data.review.gaps.length ? <strong>{data.review.gaps.map((g) => g.title).join(" e ")}</strong> : "algumas bases"},
                que {data.review.gaps.length > 1 ? "são a base" : "é a base"} de <strong>{data.review.target.title}</strong>. Isso
                é comum e já entrou numa revisão dentro das aulas.
              </>
            ) : (
              <>
                Alvo: <strong>{data.review.target.title}</strong>. Lacunas encontradas:{" "}
                {data.review.gaps.map((g) => `${g.title} (${g.chapter})`).join(", ") || "nenhuma"}.
              </>
            )}
          </p>
          <ReviewStepper diagnosis={data.review} />
        </Card>
      )}

      {DISCIPLINES.map((d) => {
        const chapters = data.chapters.filter((c) => c.discipline === d.id);
        return (
          <Card key={d.id}>
            <h2 className="mb-1 font-semibold text-slate-900">{d.title}</h2>
            <ChapterRadar title={`Domínio por capítulo · ${d.title}`} chapters={chapters} />
            <RpgBars chapters={chapters} />
          </Card>
        );
      })}
    </div>
  );
}
