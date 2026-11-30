import { useEffect, useState } from "react";

import type { Question } from "../types";
import { FlagButton } from "./content";
import { Button } from "./ui";

const LETTERS = "ABCD";

/** Nível de 1 a 5 em pontos, com o número para leitores de tela. */
function Difficulty({ level }: { level: number }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className="sr-only">Nível {level} de 5</span>
      <span aria-hidden className="flex gap-0.5">
        {[1, 2, 3, 4, 5].map((i) => (
          <span key={i} className={`h-1.5 w-1.5 rounded-full ${i <= level ? "bg-accent" : "bg-line"}`} />
        ))}
      </span>
      <span aria-hidden>Nível {level}</span>
    </span>
  );
}

export function QuestionCard({
  question,
  disabled,
  onSubmit,
  showFlag = true,
}: {
  question: Question;
  disabled?: boolean;
  onSubmit: (response: string) => void;
  showFlag?: boolean;
}) {
  const [response, setResponse] = useState("");
  useEffect(() => setResponse(""), [question.id]);

  // Atalhos de teclado nas alternativas: A–D (ou 1–4) escolhem, Enter responde.
  useEffect(() => {
    const options = question.options;
    if (!options || disabled) return;
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      if (e.ctrlKey || e.metaKey || e.altKey || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
      if (e.key === "Enter" && response && target.tagName !== "BUTTON") {
        e.preventDefault();
        onSubmit(response);
        return;
      }
      const key = e.key.toUpperCase();
      const index = LETTERS.indexOf(key) >= 0 ? LETTERS.indexOf(key) : ["1", "2", "3", "4"].indexOf(key);
      if (index >= 0 && index < options.length) {
        e.preventDefault();
        setResponse(options[index]);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [question.options, disabled, response, onSubmit]);

  return (
    <form
      className="space-y-6"
      onSubmit={(e) => {
        e.preventDefault();
        if (response.trim()) onSubmit(response.trim());
      }}
    >
      <p className="text-xl font-medium leading-relaxed text-ink">{question.stem}</p>

      {question.options ? (
        <div className="grid gap-2.5" role="radiogroup" aria-label="Alternativas">
          {question.options.map((opt, i) => {
            const selected = response === opt;
            return (
              <button
                key={opt}
                type="button"
                role="radio"
                aria-checked={selected}
                disabled={disabled}
                onClick={() => setResponse(opt)}
                className={`m-btn flex items-center gap-3.5 rounded-2xl border-2 px-4 py-3.5 text-left text-[1.0625rem] ${
                  selected
                    ? "border-primary bg-primary-soft text-ink"
                    : "border-line/80 bg-surface text-ink hover:border-primary/40"
                }`}
              >
                <span
                  aria-hidden
                  className={`grid h-8 w-8 shrink-0 place-items-center rounded-xl text-sm font-bold transition-colors ${
                    selected ? "bg-primary text-white" : "bg-raised text-ink-muted"
                  }`}
                >
                  {LETTERS[i]}
                </span>
                {opt}
              </button>
            );
          })}
        </div>
      ) : (
        <div>
          <label htmlFor={`resp-${question.id}`} className="mb-1.5 block text-sm font-medium text-ink">
            Sua resposta
          </label>
          <input
            id={`resp-${question.id}`}
            inputMode="decimal"
            autoComplete="off"
            autoFocus
            disabled={disabled}
            value={response}
            onChange={(e) => setResponse(e.target.value)}
            aria-describedby={`dica-${question.id}`}
            className="w-full rounded-2xl border-2 border-line/80 bg-surface px-4 py-3.5 text-xl text-ink transition-colors focus:border-primary focus:outline-none focus:ring-4 focus:ring-primary/15"
          />
          <p id={`dica-${question.id}`} className="mt-1.5 text-sm text-ink-muted">
            Pode usar vírgula ou fração, como 2,5 ou 3/4.
          </p>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <Button type="submit" disabled={disabled || !response.trim()} loading={disabled && Boolean(response)} className="w-full px-8 py-3 text-[0.9375rem] sm:w-auto">
          Responder
        </Button>
        {question.options && (
          <span className="hidden text-xs text-ink-muted sm:inline">Atalho: teclas A a D e Enter</span>
        )}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-t border-line/70 pt-4 text-xs text-ink-muted">
        <span className="flex flex-wrap items-center gap-x-3 gap-y-1">
          <Difficulty level={question.difficulty} />
          <span>Fonte: {question.source}</span>
        </span>
        {showFlag && <FlagButton questionId={question.id} />}
      </div>
    </form>
  );
}
