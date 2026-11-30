import { useCallback, useEffect, useState, type ReactNode } from "react";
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

  if (error) return <div className="mx-auto max-w-2xl"><ErrorBox message={error} /></div>;
  if (!activity) return <Spinner />;

  const Plain = ({ children }: { children: ReactNode }) => (
    <div className="mx-auto max-w-2xl">
      <Card className="p-6">{children}</Card>
    </div>
  );

  if (activity.kind === "nivelamento_pendente")
    return (
      <Plain>
        <h1 className="text-xl font-semibold text-ink">Antes de começar: o nivelamento</h1>
        <p className="mt-1 text-ink-muted">{activity.message}</p>
        <Link to="/aluno/nivelamento">
          <Button className="mt-4">Fazer o nivelamento</Button>
        </Link>
      </Plain>
    );
  if (activity.kind === "pausa")
    return (
      <Plain>
        <h1 className="text-xl font-semibold text-ink">Hora de uma pausa</h1>
        <p className="mt-1 text-ink-muted">{activity.message}</p>
      </Plain>
    );
  if (activity.kind === "fim")
    return (
      <Plain>
        <h1 className="text-xl font-semibold text-ink">Trilha em dia</h1>
        <p className="mt-1 text-ink-muted">{activity.message}</p>
        <Link to="/aluno/jogos">
          <Button className="mt-4" variant="secondary">
            Jogar um minijogo
          </Button>
        </Link>
      </Plain>
    );
  if (activity.kind === "bloqueado")
    return (
      <Plain>
        <h1 className="text-xl font-semibold text-ink">{activity.node!.title} ainda está bloqueada</h1>
        <p className="mt-1 text-ink-muted">Ela abre quando estas bases chegarem a 80% de domínio:</p>
        <ul className="mt-3 space-y-1.5">
          {activity.missing!.map((m) => (
            <li key={m.id}>
              <Link to={`/aluno/no/${m.id}`} className="font-medium text-primary-ink underline-offset-4 hover:underline">
                {m.title}
              </Link>{" "}
              <span className="text-sm text-ink-muted">({m.chapter})</span>
            </li>
          ))}
        </ul>
        <Button className="mt-5" variant="secondary" onClick={() => load(false)}>
          Estudar o próximo recomendado
        </Button>
      </Plain>
    );

  const inReview = activity.kind !== "questao";
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      {inReview && activity.diagnosis && (
        <Card tone="warm" className="m-rise relative overflow-hidden pl-6">
          <span aria-hidden className="absolute inset-y-0 left-0 w-1.5 bg-accent" />
          <p className="mb-3 font-medium text-ink">{activity.banner}</p>
          <ReviewStepper diagnosis={activity.diagnosis} />
        </Card>
      )}

      {activity.kind === "revisao" && activity.explanation && (
        <Card tone="cobalt" className="m-rise p-5">
          <h2 className="mb-2 font-semibold text-ink">Relembrando: {activity.node!.title}</h2>
          <ContentBody item={activity.explanation} />
        </Card>
      )}

      <Card className="m-rise p-5 sm:p-7">
        <div className="mb-6 flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="text-sm text-ink-muted">{activity.node!.chapter}</div>
            <Link to={`/aluno/no/${activity.node!.id}`} className="font-semibold text-ink underline-offset-4 hover:underline">
              {activity.node!.title}
            </Link>
          </div>
          {activity.state && <StateChip state={activity.state} small />}
        </div>
        <div key={result ? "feedback" : activity.question!.id} className="m-page">
          {!result ? (
            <QuestionCard question={activity.question!} disabled={busy} onSubmit={submit} />
          ) : (
            <Feedback
              result={result}
              onNext={() => load(keepFocus && !result.diagnosis)}
              tutor={{ questionId: activity.question!.id, nodeId: activity.node?.id }}
            />
          )}
        </div>
      </Card>
    </div>
  );
}
