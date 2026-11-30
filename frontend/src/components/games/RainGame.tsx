import { useEffect, useRef, useState } from "react";

import { Button } from "../ui";

const FALL_SECONDS = 7;

/** Chuva de respostas: os itens caem; toque nos que seguem a regra. */
export function RainGame({
  pub,
  onFinish,
}: {
  pub: { rule: string; duration_s: number; items: { id: string; label: string }[] };
  onFinish: (s: Record<string, unknown>) => void;
}) {
  const [running, setRunning] = useState(false);
  const [tapped, setTapped] = useState<string[]>([]);
  const [left, setLeft] = useState(pub.duration_s + FALL_SECONDS);
  const tappedRef = useRef<string[]>([]);
  tappedRef.current = tapped;

  useEffect(() => {
    if (!running) return;
    const t = setInterval(() => setLeft((s) => s - 1), 1000);
    return () => clearInterval(t);
  }, [running]);

  useEffect(() => {
    if (running && left <= 0) {
      setRunning(false);
      onFinish({ tapped: tappedRef.current });
    }
  }, [left, running, onFinish]);

  const spacing = pub.duration_s / pub.items.length;

  if (!running && left > 0)
    return (
      <div className="space-y-3 text-center">
        <p className="text-lg font-semibold text-slate-900">{pub.rule}</p>
        <p className="text-sm text-slate-600">
          {pub.items.length} itens vão cair em cerca de {pub.duration_s} segundos. Toque só nos certos: toque errado tira ponto.
        </p>
        <Button onClick={() => setRunning(true)}>Começar</Button>
      </div>
    );

  return (
    <div className="space-y-2">
      <div className="flex justify-between text-sm">
        <span className="font-semibold text-slate-900">{pub.rule}</span>
        <span className="tabular-nums text-slate-600">⏱ {Math.max(0, left)} s</span>
      </div>
      <div data-game className="relative h-[400px] overflow-hidden rounded-xl border border-slate-200 bg-gradient-to-b from-sky-50 to-surface">
        {pub.items.map((it, i) => {
          const isTapped = tapped.includes(it.id);
          return (
            <button
              key={it.id}
              onClick={() => !isTapped && setTapped((t) => [...t, it.id])}
              className={`absolute rounded-full border-2 px-3 py-2 text-sm font-bold shadow-sm ${
                isTapped ? "border-primary bg-primary text-white" : "border-slate-300 bg-surface text-slate-900"
              }`}
              style={{
                left: `${8 + ((i * 37) % 70)}%`,
                top: 0,
                animation: `fall ${FALL_SECONDS}s linear ${i * spacing}s forwards`,
                transform: "translateY(-48px)",
              }}
            >
              {it.label}
            </button>
          );
        })}
      </div>
      <p className="text-xs text-slate-500">Tocados: {tapped.length}</p>
    </div>
  );
}
