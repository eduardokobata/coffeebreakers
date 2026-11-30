import type { ReactNode } from "react";

import { ChispaIcon, MarcoAvatar } from "./Marco";
import { BarFill } from "./ui";

/*
 * Cenas curtas do Sobre nós e do acesso, montadas com o conteúdo real do app:
 * mensagens do bot (backend/app/services/whatsapp_study.py), questões do banco (EF06MA10),
 * lacunas do 7º B do seed e o catálogo de minijogos. São ilustrações: nada aqui é clicável.
 */

type Side = "in" | "out";

/** Balão de conversa. "in" = quem recebe (Marco), "out" = quem envia (aluno, no WhatsApp). */
function Bubble({ side, children, tone = "chat" }: { side: Side; children: ReactNode; tone?: "chat" | "app" }) {
  const base = "max-w-[86%] rounded-2xl px-3.5 py-2.5 text-[0.875rem] leading-snug shadow-card";
  if (side === "out") {
    return (
      <div className={`${base} self-end rounded-br-md bg-[#D9FDD3] text-[#111B21] dark:bg-[#144D37] dark:text-[#E9EDEF]`}>{children}</div>
    );
  }
  return (
    <div className={`${base} self-start rounded-bl-md ${tone === "chat" ? "bg-surface text-ink" : "bg-primary-soft text-ink"}`}>
      {children}
    </div>
  );
}

function SceneFrame({ title, subtitle, avatar, children }: { title: string; subtitle?: string; avatar: ReactNode; children: ReactNode }) {
  return (
    <figure className="overflow-hidden rounded-[1.75rem] bg-raised p-4 shadow-lift sm:p-5" aria-hidden>
      <div className="mb-4 flex items-center gap-3">
        {avatar}
        <div className="leading-tight">
          <div className="text-sm font-semibold text-ink">{title}</div>
          {subtitle && <div className="text-xs text-ink-muted">{subtitle}</div>}
        </div>
      </div>
      <div className="flex flex-col gap-2">{children}</div>
    </figure>
  );
}

/** O Marco nas conversas, representado pelo Marcobô na skin clássica. */
const MarcoBot = () => <MarcoAvatar skin="classico" size={36} title="Marco" />;

const Options = ({ items }: { items: string[] }) => (
  <p className="mt-1.5 font-mono text-[0.8125rem] leading-relaxed text-ink-muted">
    {items.map((o, i) => (
      <span key={o} className="block">
        {"ABCD"[i]}) {o}
      </span>
    ))}
  </p>
);

/** 1. Estudo pelo WhatsApp: questão, erro com a correção, próxima questão e acerto. */
export function WhatsAppScene() {
  return (
    <SceneFrame title="Marco" subtitle="WhatsApp" avatar={<MarcoBot />}>
      <Bubble side="out">COMEÇAR</Bubble>
      <Bubble side="in">
        <p>Quanto é 1/5 + 2/5?</p>
        <Options items={["3/5", "3/10", "2/5", "1/5"]} />
        <p className="mt-1.5">Responda A, B, C ou D.</p>
      </Bubble>
      <Bubble side="out">B</Bubble>
      <Bubble side="in">
        <p>❌ A resposta correta era: 3/5.</p>
        <p className="mt-2">Quanto é 3/4 − 1/4?</p>
        <Options items={["1/2", "2/8", "1/4", "4/4"]} />
      </Bubble>
      <Bubble side="out">A</Bubble>
      <Bubble side="in">✅ Acertou!</Bubble>
    </SceneFrame>
  );
}

/** 2. Professor: as lacunas da turma e a base que falta para um aluno, com o próximo passo. */
export function TeacherScene() {
  const gaps = [
    { title: "Comparar e ordenar frações", code: "EF06MA07", who: "Lucas, Mateus e Otávio", count: 3 },
    { title: "Somar e subtrair frações", code: "EF06MA10", who: "Lucas", count: 1 },
  ];
  return (
    <SceneFrame
      title="Turma 7º B"
      subtitle="Prof. Ana Ribeiro"
      avatar={<span className="grid h-9 w-9 place-items-center rounded-full bg-primary-soft text-sm font-bold text-primary-strong">7B</span>}
    >
      <div className="rounded-2xl bg-surface p-3.5 shadow-card">
        <div className="text-xs font-semibold text-ink-muted">Lacunas da turma em destaque</div>
        <ul className="mt-2 divide-y divide-line">
          {gaps.map((g) => (
            <li key={g.code} className="flex items-start justify-between gap-3 py-2">
              <span className="min-w-0">
                <span className="block text-[0.875rem] font-medium text-ink">{g.title}</span>
                <span className="block text-xs text-ink-muted">
                  {g.code} · {g.who}
                </span>
              </span>
              <span className="shrink-0 rounded-full bg-accent-soft px-2 py-0.5 text-xs font-semibold tabular-nums text-accent-ink">
                {g.count} {g.count === 1 ? "aluno" : "alunos"}
              </span>
            </li>
          ))}
        </ul>
      </div>
      <Bubble side="in" tone="app">
        Lucas errou equações do 1º grau com variáveis não inteiras. O Marco deduziu que a base que falta é <strong>somar e subtrair frações</strong>, do 6º ano, e a
        revisão dessa base já entrou no estudo dele.
      </Bubble>
      <div className="flex flex-wrap gap-2 pt-1">
        <span className="rounded-full bg-primary px-3 py-1.5 text-xs font-semibold text-white">Passar tarefa de revisão</span>
        <span className="rounded-full bg-surface px-3 py-1.5 text-xs font-semibold text-ink shadow-card">Ver mapa da turma</span>
      </div>
    </SceneFrame>
  );
}

/** 3. Aluno: minijogos na interface do Marco, liberados conforme as habilidades avançam. */
export function GamesScene() {
  const games = [
    { name: "Reta numérica", mode: "frações e decimais", status: "play" as const },
    { name: "Pares de memória", mode: "frações equivalentes", status: "played" as const },
    { name: "Balança equilibrada", mode: "equação do 1º grau", status: "locked" as const },
  ];
  return (
    <SceneFrame
      title="Jogos"
      subtitle="Lucas · 7º ano"
      avatar={<MarcoAvatar skin="explorador" size={36} title="Foto de perfil do Lucas: Marcobô Explorador" />}
    >
      <div className="rounded-2xl bg-surface p-3.5 shadow-card">
        <div className="flex items-baseline justify-between text-xs">
          <span className="font-semibold text-ink">Nível 3</span>
          <span className="inline-flex items-center gap-1 tabular-nums text-ink-muted">
            <ChispaIcon size={12} /> 502 Chispas
          </span>
        </div>
        <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-raised">
          <BarFill value={0.67} className="bg-accent" />
        </div>
      </div>
      <ul className="flex flex-col gap-2">
        {games.map((g) => (
          <li key={g.name} className={`flex items-center justify-between gap-3 rounded-2xl bg-surface px-3.5 py-3 shadow-card ${g.status === "locked" ? "opacity-70" : ""}`}>
            <span className="min-w-0">
              <span className="block text-[0.875rem] font-medium text-ink">{g.name}</span>
              <span className="block text-xs text-ink-muted">{g.mode}</span>
            </span>
            {g.status === "play" && <span className="rounded-full bg-accent px-3 py-1 text-xs font-semibold text-accent-on">Jogar</span>}
            {g.status === "played" && <span className="text-xs text-ink-muted">Jogado 1×</span>}
            {g.status === "locked" && <span className="text-xs text-ink-muted">Abre com a habilidade</span>}
          </li>
        ))}
      </ul>
      <Bubble side="in" tone="app">
        Boa partida na reta numérica: +20 Chispas. Desafio final preparado, uma questão de frações que vale para o seu
        domínio.
      </Bubble>
    </SceneFrame>
  );
}
