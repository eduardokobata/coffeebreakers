import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip } from "recharts";

import type { ChapterRank } from "../types";
import { MasteryBar } from "./ui";

const SERIES = "#2a78d6"; // slot 1 da paleta categórica (série única)
const GRID = "#e2e2df";
const TEXT_SECONDARY = "#52514e";

/** Radar de uma série só (o domínio do aluno por capítulo). O título nomeia a série; sem legenda. */
export function ChapterRadar({ title, chapters }: { title: string; chapters: ChapterRank[] }) {
  const data = chapters.map((c) => ({ chapter: shortTitle(c.title), full: c.title, value: Math.round(c.mastery * 100) }));
  return (
    <figure className="space-y-1">
      <figcaption className="text-sm font-semibold text-slate-800">{title}</figcaption>
      <div className="h-56 w-full">
        <ResponsiveContainer>
          <RadarChart data={data} outerRadius="70%" margin={{ top: 8, right: 36, bottom: 8, left: 36 }}>
            <PolarGrid stroke={GRID} />
            <PolarAngleAxis dataKey="chapter" tick={{ fill: TEXT_SECONDARY, fontSize: 11 }} />
            <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} tickCount={5} />
            <Radar
              dataKey="value"
              stroke={SERIES}
              strokeWidth={2}
              fill={SERIES}
              fillOpacity={0.15}
              dot={{ r: 4, fill: SERIES, stroke: "#fff", strokeWidth: 2 }}
              activeDot={{ r: 6, fill: SERIES, stroke: "#fff", strokeWidth: 2 }}
              isAnimationActive={false}
            />
            <Tooltip
              cursor={false}
              content={({ active, payload }) =>
                active && payload?.length ? (
                  <div className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs shadow">
                    <div className="font-semibold text-slate-900">{payload[0].payload.full}</div>
                    <div className="text-slate-600">Domínio: {payload[0].value}%</div>
                  </div>
                ) : null
              }
            />
          </RadarChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}

function shortTitle(title: string): string {
  const map: Record<string, string> = {
    "Grandezas e Medidas": "Medidas",
    "Probabilidade e Estatística": "Prob. e Estat.",
    "Análise linguística/semiótica": "Análise ling.",
    "Produção de textos": "Produção",
  };
  return map[title] ?? title;
}

/** Barra de habilidades estilo RPG: estágio (1–10) por capítulo + domínio. Funciona como a visão em tabela do radar. */
export function RpgBars({ chapters }: { chapters: ChapterRank[] }) {
  return (
    <ul className="space-y-3">
      {chapters.map((c) => (
        <li key={c.id}>
          <div className="mb-1 flex items-baseline justify-between gap-2 text-sm">
            <span className="font-medium text-slate-800">{c.title}</span>
            <span className="shrink-0 text-xs text-slate-600">
              Nv {c.rank.level} · {c.rank.title} · <span className="tabular-nums">{Math.round(c.mastery * 100)}%</span>
            </span>
          </div>
          <MasteryBar value={c.mastery} />
        </li>
      ))}
    </ul>
  );
}
