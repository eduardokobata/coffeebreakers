import { useState } from "react";

import { Button } from "../ui";

/** Balança: a caixas de peso x mais b de um lado, c do outro. Ache x que equilibra. */
export function BalanceGame({
  pub,
  onFinish,
}: {
  pub: { a: number; b: number; c: number; max_attempts: number };
  onFinish: (s: Record<string, unknown>) => void;
}) {
  const [x, setX] = useState(1);
  const [attempts, setAttempts] = useState<number[]>([]);
  const last = attempts[attempts.length - 1];
  const left = last !== undefined ? pub.a * last + pub.b : null;
  const diff = left === null ? 0 : left - pub.c;
  const angle = Math.max(-14, Math.min(14, diff * 1.5)); // esquerda mais pesada -> gira anti-horário
  const solved = diff === 0 && left !== null;
  const out = attempts.length >= pub.max_attempts;

  const test = () => {
    const next = [...attempts, x];
    setAttempts(next);
    const balanced = pub.a * x + pub.b === pub.c;
    if (balanced || next.length >= pub.max_attempts) setTimeout(() => onFinish({ attempts: next }), 1200);
  };

  const boxes = Array.from({ length: pub.a });
  return (
    <div className="space-y-4">
      <p className="text-center text-sm text-slate-700">
        {pub.a > 1 ? `${pub.a} caixas iguais` : "Uma caixa"} de peso <strong>x</strong>
        {pub.b > 0 && <> e um peso de <strong>{pub.b}</strong></>} de um lado; <strong>{pub.c}</strong> do outro.
      </p>
      <svg viewBox="0 0 400 220" className="w-full" role="img" aria-label={solved ? "balança equilibrada" : diff > 0 ? "lado esquerdo mais pesado" : diff < 0 ? "lado direito mais pesado" : "balança"}>
        <polygon points="200,120 180,200 220,200" fill="#52514e" />
        <g style={{ transform: `rotate(${-angle}deg)`, transformOrigin: "200px 120px", transition: "transform 0.6s ease" }}>
          <line x1="40" y1="120" x2="360" y2="120" stroke="#52514e" strokeWidth="6" strokeLinecap="round" />
          <g>
            {boxes.map((_, i) => (
              <g key={i}>
                <rect x={50 + (i % 4) * 28} y={92 - Math.floor(i / 4) * 28} width="24" height="24" rx="4" fill="#2a78d6" />
                <text x={62 + (i % 4) * 28} y={109 - Math.floor(i / 4) * 28} textAnchor="middle" fontSize="13" fill="#fff" fontWeight="700">
                  x
                </text>
              </g>
            ))}
            {pub.b > 0 && (
              <g>
                <rect x="160" y="88" width="34" height="28" rx="4" fill="#eda100" />
                <text x="177" y="107" textAnchor="middle" fontSize="13" fontWeight="700" fill="#0b0b0b">
                  {pub.b}
                </text>
              </g>
            )}
          </g>
          <g>
            <rect x="290" y="84" width="44" height="32" rx="4" fill="#eda100" />
            <text x="312" y="106" textAnchor="middle" fontSize="15" fontWeight="700" fill="#0b0b0b">
              {pub.c}
            </text>
          </g>
        </g>
      </svg>
      {left !== null && (
        <p className={`text-center text-sm font-medium ${solved ? "text-green-800" : "text-slate-700"}`} role="status">
          Com x = {last}: {pub.a > 1 ? `${pub.a} × ${last}` : last}
          {pub.b ? ` + ${pub.b}` : ""} = {left} {solved ? "= " : diff > 0 ? "> " : "< "}
          {pub.c} {solved ? "— equilibrou! 🎉" : diff > 0 ? "— lado das caixas pesou mais" : "— lado das caixas ficou leve"}
        </p>
      )}
      {!solved && !out && (
        <div className="flex items-center justify-center gap-3">
          <Button variant="secondary" onClick={() => setX(Math.max(1, x - 1))} aria-label="diminuir x">
            −
          </Button>
          <div className="w-20 text-center text-2xl font-bold tabular-nums">x = {x}</div>
          <Button variant="secondary" onClick={() => setX(Math.min(20, x + 1))} aria-label="aumentar x">
            +
          </Button>
          <Button onClick={test}>Testar</Button>
        </div>
      )}
      <p className="text-center text-xs text-slate-500">
        Tentativas: {attempts.length}/{pub.max_attempts}
      </p>
    </div>
  );
}
