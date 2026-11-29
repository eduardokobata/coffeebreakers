import { Link } from "react-router-dom";

import { Card, ErrorBox, Spinner, StateChip } from "../../components/ui";
import { DISCIPLINES, useApi } from "../../hooks";
import type { GameInfo } from "../../types";

const ICON: Record<string, string> = {
  reta_numerica: "📏",
  pares_memoria: "🃏",
  balanca: "⚖️",
  chuva_respostas: "🌧️",
  palavra_secreta: "🔤",
};

export function gamePath(g: GameInfo) {
  return `/aluno/jogos/${g.template_id}/${g.mode}/${g.node_id}`;
}

export default function Games() {
  const { data, error, loading } = useApi<GameInfo[]>("/api/minijogos");
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;
  return (
    <div className="space-y-4">
      <p className="text-sm text-slate-600">
        Jogos curtos para treinar habilidades. O desafio no fim de cada jogo é o que mais ajuda o seu domínio.
      </p>
      {DISCIPLINES.map((d) => (
        <section key={d.id} className="space-y-2">
          <h2 className="font-semibold text-slate-900">{d.title}</h2>
          {data
            .filter((g) => g.discipline === d.id)
            .map((g) => (
              <Card key={`${g.template_id}-${g.mode}-${g.node_id}`} className={g.available ? "" : "opacity-70"}>
                <div className="flex items-start gap-3">
                  <span className="text-3xl" aria-hidden>
                    {ICON[g.template_id]}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h3 className="font-semibold text-slate-900">
                        {g.title} <span className="font-normal text-slate-500">· {g.mode_label}</span>
                      </h3>
                      {g.state && <StateChip state={g.state} small />}
                    </div>
                    <p className="text-xs text-slate-500">{g.node_title}</p>
                    <p className="mt-1 text-sm text-slate-700">{g.mechanic}</p>
                    <div className="mt-2 flex items-center justify-between">
                      <span className="text-xs text-slate-500">{g.plays ? `Jogado ${g.plays}×` : "Ainda não jogado"}</span>
                      {g.available ? (
                        <Link
                          to={gamePath(g)}
                          className="rounded-xl bg-[#2a78d6] px-4 py-2 text-sm font-semibold text-white hover:bg-[#256abf]"
                        >
                          Jogar
                        </Link>
                      ) : (
                        <span className="text-xs text-slate-500">🔒 abre com a habilidade</span>
                      )}
                    </div>
                  </div>
                </div>
              </Card>
            ))}
        </section>
      ))}
    </div>
  );
}
