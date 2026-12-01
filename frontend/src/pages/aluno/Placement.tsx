import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { api, ApiError } from "../../api";
import { useAuth } from "../../auth";
import { QuestionCard } from "../../components/QuestionCard";
import { Button, Card, ErrorBox, MasteryBar, Spinner } from "../../components/ui";
import type { PlacementState, PlacementSummary } from "../../types";

export default function Placement() {
  const { me, refresh } = useAuth();
  const [state, setState] = useState<PlacementState | null | undefined>(undefined);
  const [summary, setSummary] = useState<PlacementSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api<PlacementState | null>("/api/nivelamento/atual")
      .then(setState)
      .catch((e) => setError(e instanceof ApiError ? e.message : String(e)));
  }, []);

  const start = async (rapido: boolean) => {
    setBusy(true);
    try {
      setState(await api<PlacementState>("/api/nivelamento/iniciar", { method: "POST", body: { rapido } }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  const answer = async (response: string) => {
    if (!state?.question) return;
    setBusy(true);
    try {
      const res = await api<{ state: PlacementState; summary?: PlacementSummary }>("/api/nivelamento/responder", {
        method: "POST",
        body: { question_id: state.question.id, response },
      });
      setState(res.state);
      if (res.summary) {
        setSummary(res.summary);
        refresh();
      }
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  if (error) return <ErrorBox message={error} />;
  if (state === undefined) return <Spinner />;

  if (summary)
    return (
      <Card>
        <h1 className="text-xl font-semibold text-ink">Sua trilha está pronta</h1>
        <p className="mt-2 text-ink-muted">{summary.message}</p>
        <p className="mt-2 text-sm text-ink-muted">
          Você respondeu {summary.answered} questões. Habilidades já marcadas como concluídas (provisoriamente):{" "}
          {Object.values(summary.provisionally_completed).reduce((a, b) => a + b, 0)}.
        </p>
        <Link to="/aluno">
          <Button className="mt-4">Ver minha trilha</Button>
        </Link>
      </Card>
    );

  if (!state || state.status === "concluido") {
    const done = me?.student?.placement_status === "concluido" || state?.status === "concluido";
    if (done)
      return (
        <Card>
          <p>Você já fez o nivelamento. Agora são as aulas que ajustam a sua trilha.</p>
          <Link to="/aluno">
            <Button className="mt-3">Voltar</Button>
          </Link>
        </Card>
      );
    return (
      <Card>
        <h1 className="text-xl font-semibold text-ink">Teste de nivelamento</h1>
        <p className="mt-2 text-ink-muted">
          São de 30 a 40 questões de Matemática e Português, começando pelo seu ano. Se acertar, as perguntas avançam; se
          errar, voltam para as bases. Não vale nota e dá para parar e continuar depois.
        </p>
        <div className="mt-4 flex flex-col gap-2">
          <Button onClick={() => start(false)} disabled={busy}>
            Começar nivelamento completo
          </Button>
          <Button variant="secondary" onClick={() => start(true)} disabled={busy}>
            Versão rápida da demonstração (10 questões)
          </Button>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <Card>
        <div className="mb-1 flex justify-between text-xs text-ink-muted">
          <span>Nivelamento{state.quick ? " (versão rápida)" : ""}</span>
          <span className="tabular-nums">
            {state.answered} de {state.total}
          </span>
        </div>
        <MasteryBar value={state.answered / state.total} thresholds={false} />
      </Card>
      {state.question && (
        <Card>
          <div className="mb-3 text-sm font-medium text-ink-muted">{state.node?.title}</div>
          <QuestionCard question={state.question} disabled={busy} onSubmit={answer} showFlag={false} />
        </Card>
      )}
    </div>
  );
}
