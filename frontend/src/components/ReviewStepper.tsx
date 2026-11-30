import type { Diagnosis } from "../types";

/** Caminho da revisão de base: as bases em ordem até voltar ao conteúdo original. */
export function ReviewStepper({ diagnosis }: { diagnosis: Diagnosis }) {
  if (diagnosis.status === "investigando") {
    const done = diagnosis.probes_done;
    const max = diagnosis.max_questions;
    return (
      <div className="text-sm text-ink-muted">
        <p>
          Conferindo as bases de <strong className="text-ink">{diagnosis.target.title}</strong>: {done} de no máximo {max}{" "}
          perguntas.
        </p>
        <div className="mt-2 flex gap-1" aria-hidden>
          {Array.from({ length: max }, (_, i) => (
            <span key={i} className={`h-1.5 flex-1 rounded-full ${i < done ? "bg-accent" : "bg-line"}`} />
          ))}
        </div>
      </div>
    );
  }
  return (
    <ol className="flex flex-wrap items-center gap-x-1.5 gap-y-2 text-sm" aria-label="Etapas da revisão">
      {diagnosis.steps.map((s, i) => {
        const current = diagnosis.current_step === i;
        return (
          <li key={s.node_id} className="flex items-center gap-1.5" aria-current={current ? "step" : undefined}>
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 ${
                s.done
                  ? "bg-green-50 text-green-800"
                  : current
                    ? "bg-surface font-semibold text-ink ring-2 ring-accent"
                    : "bg-surface/70 text-ink-muted"
              }`}
            >
              <span
                aria-hidden
                className={`grid h-4 w-4 place-items-center rounded-full text-[0.625rem] font-bold ${
                  s.done ? "bg-green-600 text-white" : current ? "bg-accent text-accent-on" : "bg-line text-ink-muted"
                }`}
              >
                {s.done ? "✓" : i + 1}
              </span>
              {s.title}
              {s.kind === "retorno" && <span className="font-normal text-ink-muted">(volta)</span>}
              <span className="sr-only">{s.done ? " (feita)" : current ? " (agora)" : ""}</span>
            </span>
            {i < diagnosis.steps.length - 1 && (
              <span aria-hidden className={`h-0.5 w-4 rounded-full ${s.done ? "bg-green-500" : "bg-line"}`} />
            )}
          </li>
        );
      })}
    </ol>
  );
}
