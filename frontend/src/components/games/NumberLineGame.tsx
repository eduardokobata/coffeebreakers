import { useRef, useState } from "react";

import { Button } from "../ui";

interface Props {
  min: number;
  max: number;
  items: { id: string; label: string }[];
  ticks: { at: number; label: string }[];
}

const W = 600;
const PAD = 30;

/** Reta numérica: toque (ou arraste) na reta para colocar cada número. */
export function NumberLineGame({ pub, onFinish }: { pub: Props; onFinish: (s: Record<string, unknown>) => void }) {
  const [index, setIndex] = useState(0);
  const [positions, setPositions] = useState<Record<string, number>>({});
  const [dragging, setDragging] = useState(false);
  const svgRef = useRef<SVGSVGElement>(null);
  const current = pub.items[index];

  const toValue = (clientX: number) => {
    const rect = svgRef.current!.getBoundingClientRect();
    const x = ((clientX - rect.left) / rect.width) * W;
    const ratio = Math.min(1, Math.max(0, (x - PAD) / (W - 2 * PAD)));
    return pub.min + ratio * (pub.max - pub.min);
  };
  const toX = (v: number) => PAD + ((v - pub.min) / (pub.max - pub.min)) * (W - 2 * PAD);

  const place = (clientX: number) => {
    if (!current) return;
    setPositions((p) => ({ ...p, [current.id]: toValue(clientX) }));
  };

  const confirm = () => {
    if (index + 1 < pub.items.length) setIndex(index + 1);
    else onFinish({ positions });
  };

  return (
    <div className="space-y-4">
      <div className="rounded-xl bg-blue-50 p-3 text-center">
        {current ? (
          <>
            <div className="text-xs text-slate-600">
              Número {index + 1} de {pub.items.length}: coloque na reta
            </div>
            <div className="text-3xl font-bold text-slate-900">{current.label}</div>
          </>
        ) : null}
      </div>
      <svg
        ref={svgRef}
        viewBox={`0 0 ${W} 150`}
        className="w-full touch-none select-none rounded-xl bg-slate-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2a78d6]"
        onPointerDown={(e) => {
          setDragging(true);
          place(e.clientX);
        }}
        onPointerMove={(e) => dragging && place(e.clientX)}
        onPointerUp={() => setDragging(false)}
        onPointerLeave={() => setDragging(false)}
        role="slider"
        aria-label={`Posição de ${current?.label ?? ""} na reta`}
        aria-valuemin={pub.min}
        aria-valuemax={pub.max}
        aria-valuenow={current ? positions[current.id] : undefined}
        tabIndex={0}
        onKeyDown={(e) => {
          if (!current) return;
          const step = (pub.max - pub.min) / 100;
          const v = positions[current.id] ?? (pub.min + pub.max) / 2;
          if (e.key === "ArrowRight") setPositions({ ...positions, [current.id]: Math.min(pub.max, v + step) });
          if (e.key === "ArrowLeft") setPositions({ ...positions, [current.id]: Math.max(pub.min, v - step) });
        }}
      >
        <rect x="0" y="60" width={W} height="60" fill="transparent" />
        <line x1={PAD} x2={W - PAD} y1="90" y2="90" stroke="#52514e" strokeWidth="4" strokeLinecap="round" />
        {pub.ticks.map((t) => (
          <g key={t.at}>
            <line x1={toX(t.at)} x2={toX(t.at)} y1="78" y2="102" stroke="#52514e" strokeWidth="3" />
            <text x={toX(t.at)} y="132" textAnchor="middle" fontSize="20" fill="#52514e">
              {t.label}
            </text>
          </g>
        ))}
        {pub.items.map((it, i) => {
          const v = positions[it.id];
          if (v === undefined) return null;
          const active = i === index;
          return (
            <g key={it.id}>
              <circle cx={toX(v)} cy="90" r={active ? 12 : 9} fill={active ? "#2a78d6" : "#86b6ef"} stroke="#fff" strokeWidth="3" />
              <text x={toX(v)} y={active ? 50 : 60} textAnchor="middle" fontSize={active ? 24 : 18} fontWeight="700" fill="#0b0b0b">
                {it.label}
              </text>
            </g>
          );
        })}
      </svg>
      <Button className="w-full" disabled={!current || positions[current.id] === undefined} onClick={confirm}>
        {index + 1 < pub.items.length ? "Confirmar e próximo" : "Confirmar e terminar"}
      </Button>
    </div>
  );
}
