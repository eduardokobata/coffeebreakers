import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, ApiError } from "../../api";
import { TrustLabel } from "../../components/content";
import { Feedback } from "../../components/Feedback";
import { QuestionCard } from "../../components/QuestionCard";
import { useAuth } from "../../auth";
import { IconBook, IconChevron } from "../../components/icons";
import { MarcoAvatar } from "../../components/Marco";
import { BarFill, Card, ErrorBox, MasteryBar, Spinner } from "../../components/ui";
import { useApi } from "../../hooks";
import type { AnswerResult, Dashboard, StudentHomework, StudentHomeworkDetail } from "../../types";

function HomeworkRow({ h }: { h: StudentHomework }) {
  const done = h.answered >= h.items;
  return (
    <Link to={`/aluno/tarefas/${h.id}`} className="group block">
      <Card className="flex items-center gap-4 p-5">
        <span
          aria-hidden
          className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl ${
            done ? "bg-green-50 text-green-700" : "bg-accent-soft text-accent-ink"
          }`}
        >
          {done ? "✓" : <IconBook />}
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-baseline justify-between gap-x-3">
            <span className="font-semibold text-ink">{h.title}</span>
            <span className="text-sm tabular-nums text-ink-muted">
              {h.answered} de {h.items}
            </span>
          </div>
          <div className="text-sm text-ink-muted">
            {h.teacher}
            {h.due_date && ` · entrega ${new Date(h.due_date + "T12:00").toLocaleDateString("pt-BR")}`}
          </div>
          <div className="mt-2.5 h-1.5 rounded-full bg-raised">
            <BarFill value={h.answered / h.items} className={done ? "bg-green-500" : "bg-accent"} />
          </div>
        </div>
        <IconChevron size={18} className="shrink-0 text-ink-muted transition-transform group-hover:translate-x-0.5" />
      </Card>
    </Link>
  );
}

/** Sem tarefas: em vez de um bloco vazio, o próximo passo real do aluno. */
function EmptyHomework() {
  const { me } = useAuth();
  const dash = useApi<Dashboard>(`/api/alunos/${me!.user.id}/painel`);
  const d = dash.data;
  const next = d?.review
    ? { title: "Continuar a revisão", detail: `Bases de ${d.review.target.title}`, to: "/aluno/estudar" }
    : d?.next_node
      ? { title: "Continuar estudando", detail: d.next_node.title, to: "/aluno/estudar" }
      : { title: "Ver as trilhas", detail: "Escolha uma habilidade para estudar", to: "/aluno/trilhas/matematica" };
  return (
    <section className="m-rise grid items-center gap-8 rounded-3xl border border-line/70 bg-surface p-6 shadow-card sm:p-8 md:grid-cols-[180px_1fr]">
      <div className="flex justify-center">
        <MarcoAvatar skin="detetive" size={150} title="Marcobô Detetive" />
      </div>
      <div>
        <h2 className="text-xl font-semibold text-ink">Nenhuma tarefa por enquanto</h2>
        <p className="mt-1 text-ink-muted">
          O Marcobô Detetive revirou tudo, até embaixo do tapete, e não achou nenhuma. Quando seu professor passar uma tarefa,
          ela aparece aqui. Enquanto isso:
        </p>
        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          <Link to={next.to} className="group block">
            <Card tone="cobalt" className="h-full">
              <span className="block font-semibold text-ink">{next.title}</span>
              <span className="mt-0.5 block text-sm text-ink-muted">{next.detail}</span>
            </Card>
          </Link>
          <Link to="/aluno/jogos" className="group block">
            <Card tone="warm" className="h-full">
              <span className="block font-semibold text-ink">Jogar um minijogo</span>
              <span className="mt-0.5 block text-sm text-ink-muted">Uma partida curta com desafio no fim</span>
            </Card>
          </Link>
        </div>
      </div>
    </section>
  );
}

export function HomeworkInbox() {
  const { data, error, loading } = useApi<StudentHomework[]>("/api/aluno/tarefas");
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message="Não foi possível carregar as tarefas." />;
  const todo = data.filter((h) => h.answered < h.items);
  const done = data.filter((h) => h.answered >= h.items);
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="m-rise">
        <h1 className="text-2xl font-semibold text-ink">Tarefas</h1>
        <p className="mt-1 text-sm text-ink-muted">Tarefas de casa passadas pelos seus professores.</p>
      </div>
      {data.length === 0 && <EmptyHomework />}
      {todo.length > 0 && (
        <section aria-labelledby="tarefas-fazer" className="m-rise space-y-3">
          <h2 id="tarefas-fazer" className="text-sm font-semibold text-ink-muted">
            Para fazer · {todo.length}
          </h2>
          {todo.map((h) => (
            <HomeworkRow key={h.id} h={h} />
          ))}
        </section>
      )}
      {done.length > 0 && (
        <section aria-labelledby="tarefas-feitas" className="m-rise space-y-3">
          <h2 id="tarefas-feitas" className="text-sm font-semibold text-ink-muted">
            Concluídas · {done.length}
          </h2>
          {done.map((h) => (
            <HomeworkRow key={h.id} h={h} />
          ))}
        </section>
      )}
    </div>
  );
}

export function HomeworkSolve() {
  const { id } = useParams();
  const { data, error, loading, reload } = useApi<StudentHomeworkDetail>(`/api/aluno/tarefas/${id}`);
  const [result, setResult] = useState<AnswerResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  if (loading && !data) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;
  const pending = data.questions.find((q) => !q.answered);
  const done = data.questions.filter((q) => q.answered);

  const submit = async (response: string) => {
    if (!pending) return;
    setBusy(true);
    try {
      setResult(await api<AnswerResult>(`/api/aluno/tarefas/${data.id}/itens/${pending.id}/responder`, { method: "POST", body: { response } }));
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-4">
      <Link to="/aluno/tarefas" className="text-sm text-primary-strong">
        ← Tarefas
      </Link>
      <Card>
        <div className="flex items-start justify-between gap-2">
          <h1 className="text-lg font-bold">{data.title}</h1>
          <TrustLabel item={{ trust: data.trust, label: data.label }} />
        </div>
        <p className="text-sm text-slate-600">
          {data.teacher}
          {data.instructions && ` · ${data.instructions}`}
        </p>
        <div className="mt-2">
          <MasteryBar value={done.length / data.questions.length} thresholds={false} height={6} />
        </div>
      </Card>
      {err && <ErrorBox message={err} />}
      {result ? (
        <Card>
          <Feedback
            result={result}
            nextLabel={data.questions.filter((q) => !q.answered).length > 1 ? "Próxima questão" : "Ver resultado"}
            onNext={() => {
              setResult(null);
              reload();
            }}
          />
        </Card>
      ) : pending ? (
        <Card>
          <div className="mb-2 text-xs uppercase tracking-wide text-slate-500">
            Questão {pending.position + 1} de {data.questions.length} · {pending.skills.map((s) => s.title).join(", ")}
          </div>
          <QuestionCard
            question={{ id: pending.id, stem: pending.stem, kind: pending.kind, options: pending.options, difficulty: pending.difficulty, source: "Professor(a)", skills: pending.skills.map((s) => ({ node_id: s.node_id, title: s.title ?? "", weight: s.weight })) }}
            disabled={busy}
            onSubmit={submit}
            showFlag={false}
          />
        </Card>
      ) : (
        <Card>
          <h2 className="text-lg font-semibold">Tarefa concluída</h2>
          <p className="text-sm text-slate-600">
            Você acertou {done.filter((q) => q.correct).length} de {data.questions.length}.
          </p>
          <ul className="mt-2 space-y-1 text-sm">
            {done.map((q) => (
              <li key={q.id} className={q.correct ? "text-green-900" : "text-amber-900"}>
                {q.correct ? "✓" : "✗"} {q.position + 1}. {q.stem} — sua resposta: {q.response}
                {!q.correct && ` (gabarito: ${q.expected})`}
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
