import { Link } from "react-router-dom";

import type { ClassDashboard } from "../types";

/** Escala sequencial de um matiz (azul, claro -> escuro) em 5 faixas de domínio. */
const STEPS = [
  { max: 0.2, bg: "#cde2fb", fg: "#0b0b0b", label: "0–19%" },
  { max: 0.4, bg: "#9ec5f4", fg: "#0b0b0b", label: "20–39%" },
  { max: 0.6, bg: "#6da7ec", fg: "#0b0b0b", label: "40–59%" },
  { max: 0.8, bg: "#3987e5", fg: "#ffffff", label: "60–79%" },
  { max: 1.01, bg: "#1c5cab", fg: "#ffffff", label: "80–100%" },
];

function step(v: number) {
  return STEPS.find((s) => v < s.max) ?? STEPS[STEPS.length - 1];
}

const SHORT: Record<string, string> = {
  Números: "Núm.",
  Álgebra: "Álg.",
  Geometria: "Geom.",
  "Grandezas e Medidas": "Medidas",
  "Probabilidade e Estatística": "Prob./Est.",
  Leitura: "Leitura",
  "Produção de textos": "Produção",
  Oralidade: "Oral.",
  "Análise linguística/semiótica": "Anál. ling.",
};

/** Mapa de domínio: alunos x capítulos, com a média da turma. */
export function MasteryHeatmap({ data, studentLink }: { data: ClassDashboard; studentLink: (id: string) => string }) {
  return (
    <div className="space-y-2">
      <div className="overflow-x-auto rounded-xl border border-slate-200">
        <table className="min-w-full border-separate border-spacing-[2px] bg-white text-xs">
          <thead>
            <tr>
              <th className="sticky left-0 z-[1] bg-white px-2 py-1 text-left font-semibold text-slate-700">Aluno</th>
              {data.chapters.map((c) => (
                <th key={c.id} className="px-1 py-1 text-center font-medium text-slate-600" title={c.title}>
                  {SHORT[c.title] ?? c.title}
                  <div className="text-[10px] font-normal text-slate-400">{c.discipline === "matematica" ? "MA" : "LP"}</div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.students.map((s) => (
              <tr key={s.id}>
                <td className="sticky left-0 z-[1] whitespace-nowrap bg-white px-2 py-1">
                  <Link to={studentLink(s.id)} className="font-medium text-[#1c5cab] hover:underline">
                    {s.name.split(" ")[0]} {s.name.split(" ").slice(-1)[0][0]}.
                  </Link>
                  {s.open_review && <span title="revisão em andamento"> 🔎</span>}
                </td>
                {data.chapters.map((c) => {
                  const v = s.chapters[c.id] ?? 0;
                  const st = step(v);
                  return (
                    <td
                      key={c.id}
                      className="h-8 min-w-[44px] rounded text-center tabular-nums"
                      style={{ background: st.bg, color: st.fg }}
                      title={`${s.name} · ${c.title}: ${Math.round(v * 100)}%`}
                    >
                      {Math.round(v * 100)}
                    </td>
                  );
                })}
              </tr>
            ))}
            <tr>
              <td className="sticky left-0 z-[1] bg-white px-2 py-1 font-semibold text-slate-700">Média</td>
              {data.chapters.map((c) => (
                <td key={c.id} className="h-8 rounded border-t-2 border-slate-300 text-center font-semibold tabular-nums text-slate-800">
                  {Math.round(c.class_mastery * 100)}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
      <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-600" aria-label="Legenda do domínio">
        <span>Domínio (%):</span>
        {STEPS.map((s) => (
          <span key={s.label} className="inline-flex items-center gap-1">
            <span className="inline-block h-3 w-5 rounded-sm" style={{ background: s.bg }} />
            {s.label}
          </span>
        ))}
        <span>· 🔎 revisão em andamento</span>
      </div>
    </div>
  );
}
