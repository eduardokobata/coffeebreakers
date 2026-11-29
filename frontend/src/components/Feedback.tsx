import { pct } from "../hooks";
import type { AnswerResult, NewBadge } from "../types";
import { Button, MasteryBar } from "./ui";

const CHEERS = ["Mandou bem!", "Isso aí!", "Acertou!", "Muito bom!"];

export function BadgeToasts({ badges }: { badges?: NewBadge[] }) {
  if (!badges?.length) return null;
  return (
    <div className="space-y-2">
      {badges.map((b) => (
        <div key={b.id} className="animate-pop flex items-center gap-3 rounded-xl border border-violet-200 bg-violet-50 p-3">
          <span className="text-2xl" aria-hidden>
            {b.icon}
          </span>
          <div>
            <div className="text-sm font-semibold text-violet-950">Conquista desbloqueada: {b.title}</div>
            <div className="text-xs text-violet-900">{b.description}</div>
          </div>
        </div>
      ))}
    </div>
  );
}

export function Feedback({ result, onNext, nextLabel = "Próxima" }: { result: AnswerResult; onNext: () => void; nextLabel?: string }) {
  const cheer = CHEERS[result.xp_total % CHEERS.length];
  return (
    <div className="space-y-4">
      <div
        className={`rounded-xl p-3 ${result.correct ? "bg-green-50 text-green-900" : "bg-amber-50 text-amber-900"}`}
        role="status"
      >
        <div className="text-lg font-semibold">{result.correct ? `✓ ${cheer}` : "Quase! Vamos ver juntos."}</div>
        {!result.correct && (
          <div className="mt-1 text-sm">
            Resposta esperada: <strong>{result.expected}</strong>
            {result.solution && <p className="mt-1">{result.solution}</p>}
          </div>
        )}
        <div className="mt-1 text-sm">
          +{result.xp_gained} XP{result.streak ? ` · 🔥 ${result.streak} ${result.streak === 1 ? "dia" : "dias"} seguidos` : ""}
        </div>
      </div>

      <ul className="space-y-2">
        {result.updates.map((u) => (
          <li key={u.node_id}>
            <div className="mb-1 flex justify-between text-xs text-slate-600">
              <span>{u.title}</span>
              <span className="tabular-nums">
                {pct(u.before)} → {pct(u.after)}
              </span>
            </div>
            <MasteryBar value={u.after} height={6} />
          </li>
        ))}
      </ul>

      {result.completed.map((n) => (
        <p key={n.id} className="rounded-xl bg-green-50 p-2 text-sm text-green-900">
          🏆 Você concluiu <strong>{n.title}</strong>!
        </p>
      ))}
      {result.unlocked.map((n) => (
        <p key={n.id} className="rounded-xl bg-blue-50 p-2 text-sm text-blue-900">
          🔓 Nova habilidade liberada: <strong>{n.title}</strong>
        </p>
      ))}
      <BadgeToasts badges={result.new_badges} />
      {result.diagnosis_started && result.diagnosis && (
        <p className="rounded-xl bg-orange-50 p-2 text-sm text-orange-900">
          Vamos conferir rapidinho algumas bases de <strong>{result.diagnosis.target.title}</strong>. São poucas perguntas
          e ajudam a achar o que está atrapalhando.
        </p>
      )}
      {result.diagnosis?.status === "revisao" && !result.diagnosis_started && result.diagnosis.current_step === 0 && (
        <p className="rounded-xl bg-orange-50 p-2 text-sm text-orange-900">
          Encontramos o ponto a reforçar. Agora vem uma revisão curtinha.
        </p>
      )}
      <Button onClick={onNext} className="w-full">
        {nextLabel}
      </Button>
    </div>
  );
}
