import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { api, ApiError } from "../../api";
import { TrustLabel } from "../../components/content";
import { BadgeToasts, Feedback } from "../../components/Feedback";
import { BalanceGame } from "../../components/games/BalanceGame";
import { MemoryGame } from "../../components/games/MemoryGame";
import { NumberLineGame } from "../../components/games/NumberLineGame";
import { RainGame } from "../../components/games/RainGame";
import { SecretWordGame } from "../../components/games/SecretWordGame";
import { QuestionCard } from "../../components/QuestionCard";
import { BackLink, Button, Card, ErrorBox, Spinner } from "../../components/ui";
import { pct } from "../../hooks";
import type { AnswerResult, GameFinish, GameSession } from "../../types";

export default function GamePlay() {
  const { template, mode, node } = useParams();
  const navigate = useNavigate();
  const [round, setRound] = useState(0);
  const [session, setSession] = useState<GameSession | null>(null);
  const [finish, setFinish] = useState<GameFinish | null>(null);
  const [challenge, setChallenge] = useState<AnswerResult | null>(null);
  const [error, setError] = useState<{ code: string; message: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const started = useRef<number | null>(null);

  useEffect(() => {
    if (started.current === round) return; // evita partida dupla no StrictMode
    started.current = round;
    setSession(null);
    setFinish(null);
    setChallenge(null);
    api<GameSession>("/api/minijogos/iniciar", { method: "POST", body: { template_id: template, mode, node_id: node } })
      .then(setSession)
      .catch((e) => setError(e instanceof ApiError ? { code: e.code, message: e.message } : { code: "erro", message: String(e) }));
  }, [template, mode, node, round]);

  const onFinish = useCallback(
    async (submission: Record<string, unknown>) => {
      if (!session) return;
      setBusy(true);
      try {
        setFinish(await api<GameFinish>(`/api/minijogos/${session.session_id}/finalizar`, { method: "POST", body: { submission } }));
      } catch (e) {
        setError({ code: "erro", message: e instanceof ApiError ? e.message : String(e) });
      } finally {
        setBusy(false);
      }
    },
    [session],
  );

  const answerChallenge = async (response: string) => {
    setBusy(true);
    try {
      setChallenge(
        await api<AnswerResult>(`/api/minijogos/${session!.session_id}/desafio`, { method: "POST", body: { response } }),
      );
    } finally {
      setBusy(false);
    }
  };

  if (error)
    return (
      <Card>
        {error.code === "limite_diario" ? <p className="text-lg">⏸️ {error.message}</p> : <ErrorBox message={error.message} />}
        <Link to="/aluno/jogos">
          <Button className="mt-3" variant="secondary">
            Voltar aos jogos
          </Button>
        </Link>
      </Card>
    );
  if (!session) return <Spinner label="Preparando o jogo…" />;

  const pub = session.public as never;
  return (
    <div className="space-y-4">
      <BackLink to="/aluno/jogos">Jogos</BackLink>
      <Card className="p-5">
        <div className="flex items-start justify-between gap-2">
          <div>
            <h1 className="text-xl font-semibold text-ink">{session.title}</h1>
            <p className="text-xs text-ink-muted">
              {session.node_title} · nível {session.level}
            </p>
          </div>
          <TrustLabel item={session} />
        </div>
        {!finish && <p className="mt-2 text-sm text-ink-muted">{session.mechanic}</p>}
      </Card>

      {!finish && (
        <Card className={busy ? "pointer-events-none opacity-60" : ""}>
          {session.template_id === "reta_numerica" && <NumberLineGame pub={pub} onFinish={onFinish} />}
          {session.template_id === "pares_memoria" && <MemoryGame pub={pub} onFinish={onFinish} />}
          {session.template_id === "balanca" && <BalanceGame pub={pub} onFinish={onFinish} />}
          {session.template_id === "chuva_respostas" && <RainGame pub={pub} onFinish={onFinish} />}
          {session.template_id === "palavra_secreta" && (
            <SecretWordGame sessionId={session.session_id} pub={pub} onFinish={onFinish} />
          )}
        </Card>
      )}

      {finish && (
        <Card>
          <div className="text-center">
            <div className="text-3xl" aria-label={`${Math.round(finish.score * 3)} de 3 estrelas`}>
              {[0, 1, 2].map((i) => (i < Math.round(finish.score * 3) ? "⭐" : "☆")).join(" ")}
            </div>
            <p className="mt-1 font-semibold text-ink">{finish.summary}</p>
            <p className="text-sm text-ink-muted">
              +{finish.xp_gained} Chispas · domínio {pct(finish.update.before)} → {pct(finish.update.after)}
            </p>
            <p className="mt-1 text-xs text-ink-muted">O placar do jogo conta pouco no domínio; o desafio abaixo conta mais.</p>
          </div>
          <div className="mt-3">
            <BadgeToasts badges={finish.new_badges} />
          </div>
        </Card>
      )}

      {finish && !challenge && (
        <Card>
          <h2 className="mb-3 font-semibold text-ink">🏁 Desafio final</h2>
          <QuestionCard question={finish.challenge} disabled={busy} onSubmit={answerChallenge} />
        </Card>
      )}

      {challenge && (
        <Card>
          <Feedback result={challenge} onNext={() => setRound((r) => r + 1)} nextLabel="Jogar de novo" />
          <Button variant="secondary" className="mt-2 w-full" onClick={() => navigate("/aluno/jogos")}>
            Outros jogos
          </Button>
        </Card>
      )}
    </div>
  );
}
