import { Link } from "react-router-dom";

import { useTheme } from "../theme";
import type { ClassDashboard } from "../types";
import { StudentAvatar } from "./Marco";

/* Escala sequencial de um matiz em 5 faixas de domínio. No claro, de azul-claro a cobalto
   escuro; no escuro, de azul-noite a cobalto luminoso (mais domínio = mais luz). */
const LABELS = ["0–19%", "20–39%", "40–59%", "60–79%", "80–100%"];
const MAX = [0.2, 0.4, 0.6, 0.8, 1.01];
const STEPS = {
  light: [
    { bg: "#cde2fb", fg: "#0b0b0b" },
    { bg: "#9ec5f4", fg: "#0b0b0b" },
    { bg: "#6da7ec", fg: "#0b0b0b" },
    { bg: "#3987e5", fg: "#ffffff" },
    { bg: "#1c5cab", fg: "#ffffff" },
  ],
  dark: [
    { bg: "#1d2840", fg: "#c7d2e6" },
    { bg: "#22376a", fg: "#dbe4f5" },
    { bg: "#2a4f9e", fg: "#ffffff" },
    { bg: "#3470d6", fg: "#ffffff" },
    { bg: "#6c9dff", fg: "#0b1224" },
  ],
};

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
  const steps = STEPS[useTheme().theme];
  const step = (v: number) => steps[MAX.findIndex((m) => v < m)] ?? steps[steps.length - 1];
  return (
    <div className="space-y-2">
      <div className="overflow-x-auto">
        <table className="min-w-full border-separate border-spacing-[2px] bg-surface text-xs">
          <thead>
            <tr>
              <th className="sticky left-0 z-[1] bg-surface px-2 py-1 text-left font-semibold text-ink-muted">Aluno</th>
              {data.chapters.map((c) => (
                <th key={c.id} className="px-1 py-1 text-center font-medium text-ink-muted" title={c.title}>
                  {SHORT[c.title] ?? c.title}
                  <div className="text-[0.625rem] font-normal text-slate-400">{c.discipline === "matematica" ? "MA" : "LP"}</div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.students.map((s) => (
              <tr key={s.id}>
                <td className="sticky left-0 z-[1] whitespace-nowrap bg-surface px-2 py-1">
                  <Link to={studentLink(s.id)} className="flex items-center gap-2 font-medium text-ink hover:text-primary-ink">
                    <StudentAvatar value={s.avatar} size={24} />
                    {s.name.split(" ")[0]} {s.name.split(" ").slice(-1)[0][0]}.
                    {s.open_review && (
                      <span className="h-2 w-2 rounded-full bg-accent" title="Revisão de base em andamento">
                        <span className="sr-only">(revisão em andamento)</span>
                      </span>
                    )}
                  </Link>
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
              <td className="sticky left-0 z-[1] bg-surface px-2 py-1 font-semibold text-ink-muted">Média da turma</td>
              {data.chapters.map((c) => (
                <td key={c.id} className="h-8 rounded border-t-2 border-line text-center font-semibold tabular-nums text-ink">
                  {Math.round(c.class_mastery * 100)}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
      <div className="flex flex-wrap items-center gap-2 text-[0.6875rem] text-ink-muted" aria-label="Legenda do domínio">
        <span>Domínio (%):</span>
        {steps.map((s, i) => (
          <span key={LABELS[i]} className="inline-flex items-center gap-1">
            <span className="inline-block h-3 w-5 rounded-sm" style={{ background: s.bg }} />
            {LABELS[i]}
          </span>
        ))}
        <span className="inline-flex items-center gap-1">
          · <span className="h-2 w-2 rounded-full bg-accent" /> revisão de base em andamento
        </span>
      </div>
    </div>
  );
}
