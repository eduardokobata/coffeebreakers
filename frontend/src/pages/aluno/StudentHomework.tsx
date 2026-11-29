import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, ApiError } from "../../api";
import { TrustLabel } from "../../components/content";
import { Feedback } from "../../components/Feedback";
import { QuestionCard } from "../../components/QuestionCard";
import { Card, ErrorBox, MasteryBar, Spinner } from "../../components/ui";
import { useApi } from "../../hooks";
import type { AnswerResult, StudentHomework, StudentHomeworkDetail } from "../../types";

export function HomeworkInbox() {
  const { data, error, loading } = useApi<StudentHomework[]>("/api/aluno/tarefas");
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;
  return (
    <div className="space-y-3">
      <h1 className="text-xl font-bold">Tarefas de casa</h1>
      {data.length === 0 && (
        <Card>
          <p className="text-slate-600">Nenhuma tarefa por enquanto. Quando seu professor mandar, ela aparece aqui.</p>
        </Card>
      )}
      {data.map((h) => (
        <Link key={h.id} to={`/aluno/tarefas/${h.id}`} className="block">
          <Card className="hover:border-[#2a78d6]">
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="font-semibold">{h.title}</div>
                <div className="text-xs text-slate-600">
                  {h.teacher}
                  {h.due_date && ` · entrega ${new Date(h.due_date + "T12:00").toLocaleDateString("pt-BR")}`}
                </div>
              </div>
              <span className="text-sm tabular-nums">
                {h.answered}/{h.items}
              </span>
            </div>
            <div className="mt-2">
              <MasteryBar value={h.answered / h.items} thresholds={false} height={6} />
            </div>
          </Card>
        </Link>
      ))}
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
      <Link to="/aluno/tarefas" className="text-sm text-[#1c5cab]">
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
          <h2 className="text-lg font-semibold">🎉 Tarefa concluída!</h2>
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
