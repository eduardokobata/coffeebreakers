import { useState } from "react";

import { api, ApiError } from "../../api";
import { Button, ErrorBox } from "../ui";

type Color = "certo" | "presente" | "ausente";
const STYLE: Record<Color, string> = {
  certo: "bg-[#0ca30c] text-white border-[#0ca30c]",
  presente: "bg-[#fab219] text-slate-900 border-[#fab219]",
  ausente: "bg-slate-300 text-slate-800 border-slate-300",
};
const NAME: Record<Color, string> = { certo: "lugar certo", presente: "em outro lugar", ausente: "não está na palavra" };

/** Palavra secreta: o servidor confere cada palpite (a palavra nunca vai para o navegador). */
export function SecretWordGame({
  sessionId,
  pub,
  onFinish,
}: {
  sessionId: string;
  pub: { length: number; hint: string; max_attempts: number };
  onFinish: (s: Record<string, unknown>) => void;
}) {
  const [rows, setRows] = useState<{ guess: string; colors: Color[] }[]>([]);
  const [text, setText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const send = async () => {
    setBusy(true);
    setError(null);
    try {
      const res = await api<{ guess: string; colors: Color[]; solved: boolean; attempts_left: number }>(
        `/api/minijogos/${sessionId}/palpite`,
        { method: "POST", body: { guess: text } },
      );
      setRows((r) => [...r, { guess: res.guess, colors: res.colors }]);
      setText("");
      if (res.solved || res.attempts_left === 0) setTimeout(() => onFinish({}), 900);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  const emptyRows = Math.max(0, pub.max_attempts - rows.length);
  // palavras longas usam casas menores para caber em 360–400 px
  const cell = pub.length > 7 ? "h-8 w-8 text-base" : "h-10 w-10 text-lg";
  return (
    <div className="space-y-3">
      <p className="rounded-xl bg-blue-50 p-3 text-center text-slate-800">
        💡 {pub.hint} <span className="text-slate-500">({pub.length} letras)</span>
      </p>
      <div className="space-y-1.5">
        {rows.map((r, i) => (
          <div key={i} className="flex justify-center gap-1" aria-label={`palpite ${r.guess}`}>
            {Array.from(r.guess).map((ch, j) => (
              <span
                key={j}
                className={`animate-pop flex ${cell} items-center justify-center rounded-lg border-2 font-bold uppercase ${STYLE[r.colors[j]]}`}
                title={NAME[r.colors[j]]}
                aria-label={`${ch}: ${NAME[r.colors[j]]}`}
              >
                {ch}
              </span>
            ))}
          </div>
        ))}
        {Array.from({ length: emptyRows }).map((_, i) => (
          <div key={`e${i}`} className="flex justify-center gap-1">
            {Array.from({ length: pub.length }).map((_, j) => (
              <span key={j} className={`${cell} rounded-lg border-2 border-slate-200 bg-surface`} />
            ))}
          </div>
        ))}
      </div>
      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (Array.from(text.trim()).length === pub.length) send();
        }}
      >
        <input
          value={text}
          onChange={(e) => setText(e.target.value.toLowerCase())}
          maxLength={pub.length + 2}
          autoCapitalize="none"
          autoComplete="off"
          className="min-w-0 flex-1 rounded-xl border-2 border-slate-200 px-3 py-2 text-lg tracking-widest focus:border-primary focus:outline-none"
          placeholder={`${pub.length} letras`}
          disabled={busy || emptyRows === 0}
        />
        <Button type="submit" disabled={busy || Array.from(text.trim()).length !== pub.length}>
          Tentar
        </Button>
      </form>
      {error && <ErrorBox message={error} />}
      <p className="text-center text-xs text-slate-500">
        <span className="font-semibold text-green-800">verde</span> = lugar certo ·{" "}
        <span className="font-semibold text-amber-800">amarelo</span> = em outro lugar · cinza = não está. Acentos e ç contam!
      </p>
    </div>
  );
}
