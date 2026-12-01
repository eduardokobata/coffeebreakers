import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, ApiError } from "../../api";
import { TrustLabel } from "../../components/content";
import { Feedback } from "../../components/Feedback";
import { QuestionCard } from "../../components/QuestionCard";
import { useAuth } from "../../auth";
import { IconBook, IconChevron } from "../../components/icons";
import { MarcoAvatar } from "../../components/Marco";
import { BackLink, BarFill, Button, Card, ErrorBox, MasteryBar, Spinner } from "../../components/ui";
import { useApi } from "../../hooks";
import type { AnswerResult, Dashboard, StudentHomework, StudentHomeworkDetail } from "../../types";

/** Prazo em palavras ("entrega amanhã", "atrasada 2 dias"), com o tom de urgência. */
function dueInfo(due: string | null): { text: string; urgent: boolean } | null {
  if (!due) return null;
  const today = new Date();
  today.setHours(12, 0, 0, 0);
  const days = Math.round((new Date(due + "T12:00").getTime() - today.getTime()) / 86_400_000);
  if (days < 0) return { text: days === -1 ? "atrasada 1 dia" : `atrasada ${-days} dias`, urgent: true };
  if (days === 0) return { text: "entrega hoje", urgent: true };
  if (days === 1) return { text: "entrega amanhã", urgent: true };
  if (days <= 6) return { text: `entrega em ${days} dias`, urgent: false };
  return { text: `entrega ${new Date(due + "T12:00").toLocaleDateString("pt-BR")}`, urgent: false };
}

function HomeworkRow({ h }: { h: StudentHomework }) {
  const done = h.answered >= h.items;
  const due = done ? null : dueInfo(h.due_date);
  const action = done ? "Ver resultado" : h.answered > 0 ? "Continuar" : "Começar";
  return (
    <Link to={`/aluno/tarefas/${h.id}`} className="group block rounded-2xl" aria-label={`${action}: ${h.title}`}>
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
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <span className="font-semibold text-ink">{h.title}</span>
            {due && (
              <span
                className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                  due.urgent ? "bg-accent-soft text-accent-ink" : "bg-raised text-ink-muted"
                }`}
              >
                {due.text}
              </span>
            )}
          </div>
          <div className="mt-0.5 text-sm text-ink-muted">
            {h.teacher} ·{" "}
            <span className="tabular-nums">
              {done ? `${h.correct} de ${h.items} acertos` : `${h.answered} de ${h.items} respondidas`}
            </span>
          </div>
          <div className="mt-2.5 h-1.5 rounded-full bg-raised">
            <BarFill value={h.answered / h.items} className={done ? "bg-green-500" : "bg-accent"} />
          </div>
        </div>
        <span
          className={`m-btn hidden shrink-0 rounded-full px-4 py-1.5 text-sm font-semibold sm:inline-block ${
            done ? "border border-line text-ink group-hover:bg-raised" : "bg-accent text-accent-on group-hover:brightness-95"
          }`}
        >
          {action}
        </span>
        <IconChevron size={18} className="shrink-0 text-ink-muted transition-transform group-hover:translate-x-0.5 sm:hidden" />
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
      <BackLink to="/aluno/tarefas">Tarefas</BackLink>
      <Card className="p-5">
        <div className="flex items-start justify-between gap-2">
          <h1 className="text-xl font-semibold text-ink">{data.title}</h1>
          <TrustLabel item={{ trust: data.trust, label: data.label }} />
        </div>
        <p className="mt-1 text-sm text-ink-muted">
          {data.teacher}
          {data.instructions && ` · ${data.instructions}`}
        </p>
        <div className="mt-4 flex items-center gap-3">
          <div className="flex-1">
            <MasteryBar value={done.length / data.questions.length} thresholds={false} height={6} />
          </div>
          <span className="shrink-0 text-sm font-semibold tabular-nums text-ink">
            {done.length} de {data.questions.length}
          </span>
        </div>
      </Card>
      {err && <ErrorBox message={err} />}
      {result ? (
        <Card className="p-5 sm:p-7">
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
        <Card className="p-5 sm:p-7">
          <div className="mb-5 text-sm text-ink-muted">
            <span className="font-semibold text-ink">
              Questão {pending.position + 1} de {data.questions.length}
            </span>
            {pending.skills.length > 0 && ` · ${pending.skills.map((s) => s.title).join(", ")}`}
          </div>
          <QuestionCard
            question={{ id: pending.id, stem: pending.stem, kind: pending.kind, options: pending.options, difficulty: pending.difficulty, source: "Professor(a)", skills: pending.skills.map((s) => ({ node_id: s.node_id, title: s.title ?? "", weight: s.weight })) }}
            disabled={busy}
            onSubmit={submit}
            showFlag={false}
          />
        </Card>
      ) : (
        <Card className="p-5 sm:p-7">
          <h2 className="text-xl font-semibold text-ink">Tarefa concluída</h2>
          <p className="mt-1 text-ink-muted">
            Você acertou <strong className="tabular-nums text-ink">{done.filter((q) => q.correct).length}</strong> de{" "}
            {data.questions.length}.
          </p>
          <ul className="mt-4 space-y-2 text-sm">
            {done.map((q) => (
              <li
                key={q.id}
                className={`flex gap-3 rounded-xl border p-3 ${q.correct ? "border-green-200 bg-green-50/60" : "border-amber-200 bg-amber-50/60"}`}
              >
                <span
                  aria-hidden
                  className={`grid h-6 w-6 shrink-0 place-items-center rounded-full text-xs font-bold text-white ${q.correct ? "bg-green-600" : "bg-amber-600"}`}
                >
                  {q.correct ? "✓" : "✗"}
                </span>
                <span className="min-w-0 text-ink">
                  <span className="font-medium">
                    {q.position + 1}. {q.stem}
                  </span>
                  <span className="block text-ink-muted">
                    Sua resposta: {q.response}
                    {!q.correct && ` · gabarito: ${q.expected}`}
                  </span>
                </span>
              </li>
            ))}
          </ul>
          <Link to="/aluno/tarefas" className="mt-5 inline-block">
            <Button variant="secondary">Voltar às tarefas</Button>
          </Link>
        </Card>
      )}
    </div>
  );
}
