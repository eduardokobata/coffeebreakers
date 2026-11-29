import { useEffect, useState } from "react";

import type { Question } from "../types";
import { FlagButton } from "./content";
import { Button } from "./ui";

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

  return (
    <form
      className="space-y-4"
      onSubmit={(e) => {
        e.preventDefault();
        if (response.trim()) onSubmit(response.trim());
      }}
    >
      <p className="text-[17px] leading-relaxed text-slate-900">{question.stem}</p>
      {question.options ? (
        <div className="grid gap-2" role="radiogroup">
          {question.options.map((opt, i) => (
            <button
              key={opt}
              type="button"
              role="radio"
              aria-checked={response === opt}
              disabled={disabled}
              onClick={() => setResponse(opt)}
              className={`flex items-center gap-3 rounded-xl border-2 px-3 py-3 text-left text-[15px] transition ${
                response === opt
                  ? "border-[#2a78d6] bg-blue-50 text-slate-900"
                  : "border-slate-200 bg-white text-slate-800 hover:border-slate-300"
              }`}
            >
              <span
                className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                  response === opt ? "bg-[#2a78d6] text-white" : "bg-slate-100 text-slate-600"
                }`}
              >
                {String.fromCharCode(65 + i)}
              </span>
              {opt}
            </button>
          ))}
        </div>
      ) : (
        <label className="block">
          <span className="mb-1 block text-sm text-slate-600">Sua resposta (pode usar vírgula ou fração, ex.: 2,5 ou 3/4)</span>
          <input
            inputMode="decimal"
            autoFocus
            disabled={disabled}
            value={response}
            onChange={(e) => setResponse(e.target.value)}
            className="w-full rounded-xl border-2 border-slate-200 px-3 py-3 text-lg focus:border-[#2a78d6] focus:outline-none"
          />
        </label>
      )}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Button type="submit" disabled={disabled || !response.trim()}>
          Responder
        </Button>
        {showFlag && <FlagButton questionId={question.id} />}
      </div>
      <p className="text-[11px] text-slate-400">
        Fonte: {question.source} · nível {question.difficulty}/5
      </p>
    </form>
  );
}
