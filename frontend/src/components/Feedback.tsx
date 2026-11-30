import { pct } from "../hooks";
import type { AnswerResult, NewBadge } from "../types";
import { ChispaIcon } from "./Marco";
import { TutorChat } from "./TutorChat";
import { Button, MasteryBar } from "./ui";

export function BadgeToasts({ badges }: { badges?: NewBadge[] }) {
  if (!badges?.length) return null;
  return (
    <div className="space-y-2">
      {badges.map((b) => (
        <div key={b.id} className="animate-pop flex items-center gap-3 rounded-xl border border-orange-200 bg-orange-50 p-3">
          <span className="text-2xl" aria-hidden>
            {b.icon}
          </span>
          <div>
            <div className="text-sm font-semibold text-orange-950">Conquista desbloqueada: {b.title}</div>
            <div className="text-xs text-orange-900">{b.description}</div>
          </div>
        </div>
      ))}
    </div>
  );
}

export function Feedback({
  result,
  onNext,
  nextLabel = "Próxima",
  tutor,
}: {
  result: AnswerResult;
  onNext: () => void;
  nextLabel?: string;
  /** Questão respondida: abre o tira-dúvidas com IA quando o aluno erra. */
  tutor?: { questionId: string; nodeId?: string };
}) {
  return (
    <div className="space-y-4">
      <div
        className={`relative overflow-hidden rounded-2xl p-4 pl-5 ${
          result.correct ? "m-settle bg-green-50 text-green-900" : "m-nudge bg-amber-50 text-amber-900"
        }`}
        role="status"
      >
        <span aria-hidden className={`absolute inset-y-0 left-0 w-1.5 ${result.correct ? "bg-green-500" : "bg-amber-500"}`} />
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <div className="text-lg font-semibold">{result.correct ? "✓ Resposta certa" : "Ainda não. Veja a resolução."}</div>
          <span className="m-chispa-gain inline-flex items-center gap-1 rounded-full bg-accent px-2.5 py-0.5 text-xs font-semibold tabular-nums text-accent-on">
            <ChispaIcon size={13} className="[&>path:first-child]:fill-current" />+{result.xp_gained} {result.xp_gained === 1 ? "Chispa" : "Chispas"}
          </span>
        </div>
        {!result.correct && (
          <div className="mt-1.5 text-sm">
            Resposta esperada: <strong>{result.expected}</strong>
            {result.solution && <p className="mt-1">{result.solution}</p>}
          </div>
        )}
        {result.streak ? (
          <div className="mt-1.5 text-sm">
            🔥 {result.streak} {result.streak === 1 ? "dia seguido" : "dias seguidos"}
          </div>
        ) : null}
      </div>

      {!result.correct && tutor && <TutorChat questionId={tutor.questionId} nodeId={tutor.nodeId} />}

      <ul className="m-stagger space-y-2">
        {result.updates.map((u) => (
          <li key={u.node_id}>
            <div className="mb-1 flex justify-between text-xs text-ink-muted">
              <span>{u.title}</span>
              <span className="tabular-nums">
                {pct(u.before)} → {pct(u.after)}
              </span>
            </div>
            {/* a barra parte do domínio de antes e anda até o novo; se subiu, um brilho passa por ela */}
            <MasteryBar value={u.after} from={u.before} height={6} />
          </li>
        ))}
      </ul>

      {result.completed.map((n) => (
        <p key={n.id} className="m-settle rounded-xl bg-green-50 p-2 text-sm text-green-900" style={{ animationDelay: "240ms" }}>
          🏆 Você concluiu <strong>{n.title}</strong>.
        </p>
      ))}
      {result.unlocked.map((n) => (
        <p key={n.id} className="m-settle rounded-xl bg-blue-50 p-2 text-sm text-blue-900" style={{ animationDelay: "300ms" }}>
          🔓 Nova habilidade liberada: <strong>{n.title}</strong>
        </p>
      ))}
      <BadgeToasts badges={result.new_badges} />
      {result.diagnosis_started && result.diagnosis && (
        <p className="rounded-xl bg-orange-50 p-2 text-sm text-orange-900">
          Antes de seguir, o Marco vai conferir algumas bases de <strong>{result.diagnosis.target.title}</strong>. São
          poucas perguntas, para achar o que está dificultando.
        </p>
      )}
      {result.diagnosis?.status === "revisao" && !result.diagnosis_started && result.diagnosis.current_step === 0 && (
        <p className="rounded-xl bg-orange-50 p-2 text-sm text-orange-900">
          Encontramos a base que precisa de reforço. A revisão começa agora.
        </p>
      )}
      <Button onClick={onNext} className="w-full">
        {nextLabel}
      </Button>
    </div>
  );
}
