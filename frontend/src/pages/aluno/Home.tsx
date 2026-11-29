import { Link } from "react-router-dom";

import { useAuth } from "../../auth";
import { ChapterRadar, RpgBars } from "../../components/charts";
import { ReportCard } from "../../components/ReportCard";
import { ReviewStepper } from "../../components/ReviewStepper";
import { Button, Card, ErrorBox, Spinner } from "../../components/ui";
import { DISCIPLINES, useApi } from "../../hooks";
import type { Dashboard, StudentHomework } from "../../types";

export default function Home() {
  const { me } = useAuth();
  const { data, error, loading } = useApi<Dashboard>(`/api/alunos/${me!.user.id}/painel`);
  const homework = useApi<StudentHomework[]>("/api/aluno/tarefas");
  const pendingHomework = (homework.data ?? []).filter((h) => h.answered < h.items);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro ao carregar"} />;

  const firstName = data.student.name.split(" ")[0];
  const placementDone = data.student.placement_status === "concluido";
  const lvl = data.level;

  return (
    <div className="space-y-4">
      <Card className="bg-gradient-to-br from-[#1c5cab] to-[#2a78d6] text-white">
        <div className="flex items-center justify-between">
          <p className="text-sm opacity-90">Oi, {firstName}!</p>
          <Link to="/aluno/conquistas" className="rounded-full bg-white/20 px-3 py-1 text-xs font-semibold hover:bg-white/30">
            🔥 {data.streak} {data.streak === 1 ? "dia" : "dias"} · Conquistas →
          </Link>
        </div>
        <div className="mt-1 flex items-end justify-between">
          <div>
            <div className="text-2xl font-bold">Nível {lvl.level}</div>
            <div className="text-xs opacity-90">
              {data.student.xp} XP · faltam {lvl.xp_to_next} para o próximo nível
            </div>
          </div>
          <Link to="/aluno/conquistas" className="text-5xl" aria-label="seu avatar e conquistas">
            {data.avatar}
          </Link>
        </div>
        <div className="mt-3 h-2 w-full rounded-full bg-white/30">
          <div
            className="h-full rounded-full bg-white"
            style={{ width: `${(lvl.xp_in_level / (lvl.xp_in_level + lvl.xp_to_next)) * 100}%` }}
          />
        </div>
      </Card>

      {!placementDone ? (
        <Card className="border-[#2a78d6]">
          <h2 className="text-lg font-semibold">Vamos montar a sua trilha</h2>
          <p className="mt-1 text-sm text-slate-600">
            Primeiro um teste de nivelamento, começando pelo {data.student.grade}º ano. Ele não vale nota: serve só para o
            app saber por onde você começa.
          </p>
          <Link to="/aluno/nivelamento">
            <Button className="mt-3">Fazer o nivelamento</Button>
          </Link>
        </Card>
      ) : (
        <>
          {data.review && (
            <Card className="border-orange-200 bg-orange-50/50">
              <h2 className="font-semibold text-slate-900">Revisão rápida em andamento</h2>
              <p className="mb-2 text-sm text-slate-700">
                Para ir bem em <strong>{data.review.target.title}</strong>, vale fortalecer algumas bases antes. É curtinho!
              </p>
              <ReviewStepper diagnosis={data.review} />
              <Link to="/aluno/estudar">
                <Button className="mt-3">Continuar revisão</Button>
              </Link>
            </Card>
          )}
          {!data.review && data.next_node && (
            <Card>
              <p className="text-xs uppercase tracking-wide text-slate-500">Próximo passo</p>
              <h2 className="text-lg font-semibold text-slate-900">{data.next_node.title}</h2>
              <p className="text-sm text-slate-500">{data.next_node.chapter}</p>
              <div className="mt-3 flex gap-2">
                <Link to="/aluno/estudar">
                  <Button>Continuar estudando</Button>
                </Link>
                <Link to={`/aluno/no/${data.next_node.id}`}>
                  <Button variant="secondary">Ver explicação</Button>
                </Link>
              </div>
            </Card>
          )}
        </>
      )}

      {placementDone && <ReportCard studentId={me!.user.id} compact />}

      {pendingHomework.length > 0 && (
        <Link to="/aluno/tarefas" className="block">
          <Card className="flex items-center gap-3 border-violet-200 bg-violet-50/60 hover:border-violet-400">
            <span className="text-3xl" aria-hidden>
              📚
            </span>
            <div>
              <div className="font-semibold text-slate-900">
                {pendingHomework.length === 1 ? "1 tarefa de casa" : `${pendingHomework.length} tarefas de casa`} para fazer
              </div>
              <div className="text-sm text-slate-600">{pendingHomework[0].title} · {pendingHomework[0].teacher}</div>
            </div>
          </Card>
        </Link>
      )}

      {DISCIPLINES.map((d) => {
        const chapters = data.chapters.filter((c) => c.discipline === d.id);
        return (
          <Card key={d.id}>
            <div className="mb-2 flex items-center justify-between">
              <h2 className="font-semibold text-slate-900">{d.title}</h2>
              <Link to={`/aluno/trilhas/${d.id}`} className="text-sm text-[#1c5cab]">
                Ver trilha →
              </Link>
            </div>
            <ChapterRadar title={`Domínio por capítulo · ${d.title}`} chapters={chapters} />
            <RpgBars chapters={chapters} />
          </Card>
        );
      })}

      <Link to="/aluno/jogos" className="block">
        <Card className="flex items-center gap-3 hover:border-[#2a78d6]">
          <span className="text-3xl" aria-hidden>
            🎮
          </span>
          <div>
            <div className="font-semibold text-slate-900">Minijogos</div>
            <div className="text-sm text-slate-600">Reta numérica, balança, palavra secreta e mais.</div>
          </div>
        </Card>
      </Link>

      <button
        disabled
        className="w-full rounded-xl border border-dashed border-slate-300 py-3 text-sm text-slate-400"
        title="O tutor por conversa está previsto para depois da PoC"
      >
        💬 Tutor por conversa (em breve)
      </button>
    </div>
  );
}
