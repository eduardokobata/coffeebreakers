import type { Diagnosis } from "../types";

/** Caminho da seção de revisão: sobe pelas bases até o nó original. */
export function ReviewStepper({ diagnosis }: { diagnosis: Diagnosis }) {
  if (diagnosis.status === "investigando") {
    return (
      <p className="text-sm text-slate-600">
        Conferindo as bases de <strong>{diagnosis.target.title}</strong> ({diagnosis.probes_done} de no máximo{" "}
        {diagnosis.max_questions} perguntas rápidas).
      </p>
    );
  }
  return (
    <ol className="flex flex-wrap items-center gap-1 text-xs" aria-label="Etapas da revisão">
      {diagnosis.steps.map((s, i) => {
        const current = diagnosis.current_step === i;
        return (
          <li key={s.node_id} className="flex items-center gap-1">
            <span
              className={`rounded-full border px-2 py-1 ${
                s.done
                  ? "border-green-200 bg-green-50 text-green-900"
                  : current
                    ? "border-[#2a78d6] bg-blue-50 font-semibold text-slate-900"
                    : "border-slate-200 bg-white text-slate-600"
              }`}
            >
              {s.done ? "✓ " : current ? "● " : ""}
              {s.title}
              {s.kind === "retorno" && " (volta)"}
            </span>
            {i < diagnosis.steps.length - 1 && <span className="text-slate-400">→</span>}
          </li>
        );
      })}
    </ol>
  );
}
