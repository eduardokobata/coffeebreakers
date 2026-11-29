import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { api, ApiError } from "../../api";
import { ContentBody } from "../../components/content";
import { QuestionCard } from "../../components/QuestionCard";
import { ReviewStepper } from "../../components/ReviewStepper";
import { Feedback } from "../../components/Feedback";
import { Button, Card, ErrorBox, Spinner, StateChip } from "../../components/ui";
import type { Activity, AnswerResult } from "../../types";

export default function Study() {
  const [params] = useSearchParams();
  const focus = params.get("no");
  const [activity, setActivity] = useState<Activity | null>(null);
  const [result, setResult] = useState<AnswerResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [keepFocus, setKeepFocus] = useState(Boolean(focus));

  const load = useCallback(async (useFocus: boolean) => {
    setBusy(true);
    setResult(null);
    try {
      const q = useFocus && focus ? `?no=${focus}` : "";
      setActivity(await api<Activity>(`/api/estudo/proximo${q}`));
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }, [focus]);

  useEffect(() => {
    load(Boolean(focus));
  }, [load, focus]);

  const submit = async (response: string) => {
    if (!activity?.question) return;
    setBusy(true);
    try {
      const res = await api<AnswerResult>("/api/estudo/responder", {
        method: "POST",
        body: { question_id: activity.question.id, response, context: activity.context },
      });
      setResult(res);
      if (res.diagnosis_started) setKeepFocus(false);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  if (error) return <ErrorBox message={error} />;
  if (!activity) return <Spinner />;

  if (activity.kind === "nivelamento_pendente")
    return (
      <Card>
        <p className="text-slate-700">{activity.message}</p>
        <Link to="/aluno/nivelamento">
          <Button className="mt-3">Fazer o nivelamento</Button>
        </Link>
      </Card>
    );
  if (activity.kind === "pausa")
    return (
      <Card>
        <p className="text-lg">⏸️ {activity.message}</p>
      </Card>
    );
  if (activity.kind === "fim")
    return (
      <Card>
        <p className="text-lg">🎉 {activity.message}</p>
      </Card>
    );
  if (activity.kind === "bloqueado")
    return (
      <Card>
        <h2 className="font-semibold">🔒 {activity.node!.title} ainda está bloqueada</h2>
        <p className="mt-1 text-sm text-slate-600">Ela abre quando estas bases chegarem a 80%:</p>
        <ul className="mt-2 space-y-1">
          {activity.missing!.map((m) => (
            <li key={m.id}>
              <Link to={`/aluno/no/${m.id}`} className="text-[#1c5cab] underline">
                {m.title}
              </Link>{" "}
              <span className="text-xs text-slate-500">({m.chapter})</span>
            </li>
          ))}
        </ul>
        <Button className="mt-3" variant="secondary" onClick={() => load(false)}>
          Estudar o próximo recomendado
        </Button>
      </Card>
    );

  const inReview = activity.kind !== "questao";
  return (
    <div className="space-y-4">
      {inReview && activity.diagnosis && (
        <Card className="border-orange-200 bg-orange-50/60">
          <p className="mb-2 text-sm font-medium text-slate-900">{activity.banner}</p>
          <ReviewStepper diagnosis={activity.diagnosis} />
        </Card>
      )}

      {activity.kind === "revisao" && activity.explanation && (
        <Card>
          <h2 className="mb-2 font-semibold text-slate-900">Relembrando: {activity.node!.title}</h2>
          <ContentBody item={activity.explanation} />
        </Card>
      )}

      <Card>
        <div className="mb-3 flex items-center justify-between gap-2">
          <div>
            <div className="text-xs uppercase tracking-wide text-slate-500">{activity.node!.chapter}</div>
            <Link to={`/aluno/no/${activity.node!.id}`} className="font-semibold text-slate-900 hover:underline">
              {activity.node!.title}
            </Link>
          </div>
          {activity.state && <StateChip state={activity.state} small />}
        </div>
        {!result ? (
          <QuestionCard question={activity.question!} disabled={busy} onSubmit={submit} />
        ) : (
          <Feedback result={result} onNext={() => load(keepFocus && !result.diagnosis)} />
        )}
      </Card>

      {!inReview && (
        <button
          disabled
          className="w-full rounded-xl border border-dashed border-slate-300 py-2.5 text-sm text-slate-400"
          title="Previsto para depois da PoC"
        >
          💬 Pedir ajuda ao tutor (em breve)
        </button>
      )}
    </div>
  );
}
