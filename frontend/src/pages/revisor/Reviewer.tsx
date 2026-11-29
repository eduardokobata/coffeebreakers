import { useState } from "react";

import { api, ApiError } from "../../api";
import { TrustLabel } from "../../components/content";
import { Button, Card, CodeBadge, ErrorBox, MasteryBar, Spinner } from "../../components/ui";
import { useApi } from "../../hooks";
import type {
  ContentPackage,
  EngagementMetrics,
  GeneratedQuestion,
  GeneratedQuestionStatus,
  GenerationResult,
  GraphProposal,
  ReviewFlag,
  ReviewQueue,
} from "../../types";

const TABS = [
  { id: "fila", label: "Fila" },
  { id: "questoes", label: "Questões" },
  { id: "pacotes", label: "Pacotes" },
  { id: "propostas", label: "Vínculos" },
  { id: "metricas", label: "Métricas" },
] as const;

/** Ação que exige justificativa por escrito (rejeições). */
function JustifiedAction({ label, onSubmit }: { label: string; onSubmit: (text: string) => Promise<void> }) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [error, setError] = useState<string | null>(null);
  if (!open)
    return (
      <Button variant="secondary" onClick={() => setOpen(true)}>
        {label}
      </Button>
    );
  return (
    <div className="w-full space-y-2 rounded-xl bg-slate-50 p-2">
      <textarea
        className="w-full rounded-lg border border-slate-300 p-2 text-sm"
        rows={2}
        placeholder="Justificativa (obrigatória)"
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      {error && <ErrorBox message={error} />}
      <div className="flex gap-2">
        <Button
          onClick={async () => {
            try {
              await onSubmit(text);
              setOpen(false);
            } catch (e) {
              setError(e instanceof ApiError ? e.message : String(e));
            }
          }}
        >
          Confirmar
        </Button>
        <Button variant="ghost" onClick={() => setOpen(false)}>
          Cancelar
        </Button>
      </div>
    </div>
  );
}

function Flags({ flags, onResolve }: { flags: ReviewFlag[]; onResolve?: (id: string, note: string) => Promise<void> }) {
  if (!flags.length) return null;
  return (
    <ul className="mt-2 space-y-1">
      {flags.map((f) => (
        <li key={f.id} className="rounded-lg border border-orange-200 bg-orange-50 p-2 text-xs text-orange-950">
          ⚑ “{f.reason || "sem comentário"}” — {f.reporter_role}
          {onResolve && (
            <div className="mt-1">
              <JustifiedAction label="Resolver com nota" onSubmit={(t) => onResolve(f.id, t)} />
            </div>
          )}
        </li>
      ))}
    </ul>
  );
}

function Queue() {
  const { data, error, loading, reload } = useApi<ReviewQueue>("/api/revisao/fila");
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;
  const post = async (path: string, body?: unknown) => {
    await api(path, { method: "POST", body });
    await reload();
  };
  const resolve = (id: string, note: string) => post(`/api/revisao/sinalizacoes/${id}/resolver`, { justificativa: note });
  return (
    <div className="space-y-4">
      <p className="text-sm text-slate-600">
        Itens sinalizados e itens gerados ainda não validados. Os mais sinalizados e mais usados aparecem primeiro.
      </p>
      <h2 className="font-semibold">Explicações ({data.content.length})</h2>
      {data.content.map((c) => (
        <Card key={c.id}>
          <div className="flex flex-wrap items-center gap-2">
            <CodeBadge code={c.node.id} />
            <span className="text-sm font-medium">{c.node.title}</span>
            <span className="text-xs text-slate-500">· {c.variant} · usado {c.usage_count}×</span>
          </div>
          <div className="mt-2">
            <TrustLabel item={c} />
          </div>
          <p className="mt-2 text-sm leading-relaxed text-slate-800">{c.body}</p>
          <Flags flags={c.flags} onResolve={c.can_change ? undefined : resolve} />
          {c.can_change ? (
            <div className="mt-3 flex flex-wrap gap-2">
              <Button onClick={() => post(`/api/revisao/conteudo/${c.id}/validar`)}>Validar</Button>
              <JustifiedAction label="Rejeitar" onSubmit={(t) => post(`/api/revisao/conteudo/${c.id}/rejeitar`, { justificativa: t })} />
            </div>
          ) : (
            <p className="mt-2 text-[11px] text-slate-500">Conteúdo aprovado não muda durante o protótipo: resolva a sinalização com uma nota.</p>
          )}
        </Card>
      ))}

      <h2 className="font-semibold">Questões sinalizadas ({data.questions.length})</h2>
      {data.questions.map((q) => (
        <Card key={q.id}>
          <div className="flex items-center gap-2">
            <CodeBadge code={q.id} />
            <span className="text-xs text-slate-500">{q.status}</span>
          </div>
          <p className="mt-1 text-sm">{q.stem}</p>
          <p className="text-xs text-slate-600">Gabarito do banco: {q.answer}</p>
          <Flags flags={q.flags} onResolve={resolve} />
          <div className="mt-2">
            <JustifiedAction label="Suspender questão" onSubmit={(t) => post(`/api/revisao/questoes/${q.id}/suspender`, { justificativa: t })} />
          </div>
        </Card>
      ))}

      <h2 className="font-semibold">Variações de minijogos geradas ({data.minigames.length})</h2>
      {data.minigames.map((g) => (
        <Card key={g.id}>
          <div className="text-sm font-medium">
            {g.title} · {g.mode} · nível {g.level} · {g.node.title}
          </div>
          <p className="text-xs text-slate-500">Jogada {g.play_count}× · passou na autoverificação por código</p>
          <pre className="mt-2 max-h-40 overflow-auto rounded-lg bg-slate-50 p-2 text-[11px]">{JSON.stringify(g.params, null, 1)}</pre>
          <div className="mt-2 flex flex-wrap gap-2">
            <Button onClick={() => post(`/api/revisao/minijogos/${g.id}/decidir`, { status: "aprovado" })}>Validar</Button>
            <JustifiedAction label="Rejeitar" onSubmit={(t) => post(`/api/revisao/minijogos/${g.id}/decidir`, { status: "rejeitado", justificativa: t })} />
          </div>
        </Card>
      ))}

      {data.auto_rejected.length > 0 && (
        <>
          <h2 className="font-semibold">Reprovados na verificação automática</h2>
          {data.auto_rejected.map((r) => (
            <Card key={r.id} className="bg-slate-50">
              <div className="text-sm font-medium">
                {r.node.title} · {r.variant}
              </div>
              <p className="mt-1 text-xs text-red-800">{r.notes}</p>
              <p className="mt-1 text-xs text-slate-600">O aluno viu a variante aprovada no lugar deste texto.</p>
            </Card>
          ))}
        </>
      )}
    </div>
  );
}

const GEN_STATUS: Record<GeneratedQuestionStatus, { label: string; cls: string }> = {
  em_revisao: { label: "Em revisão", cls: "bg-amber-50 text-amber-900" },
  reprovada_verificacao: { label: "Reprovada na verificação", cls: "bg-red-50 text-red-900" },
  aprovado: { label: "✓ Aprovada (no banco)", cls: "bg-green-50 text-green-900" },
  rejeitada: { label: "✗ Rejeitada", cls: "bg-slate-100 text-slate-700" },
};

function GeneratedCard({ q, onDecide }: { q: GeneratedQuestion; onDecide: (status: string, note?: string) => Promise<void> }) {
  const st = GEN_STATUS[q.status];
  return (
    <Card>
      <div className="flex flex-wrap items-center gap-2">
        <CodeBadge code={q.node.id} />
        <span className="text-sm font-medium">{q.node.title}</span>
        <span className={`rounded-full px-2 py-0.5 text-xs ${st.cls}`}>{st.label}</span>
        <span className="text-xs text-slate-500">
          · nível {q.difficulty} · {q.kind === "numerica" ? "numérica" : "múltipla escolha"} · {q.generated_by}
        </span>
      </div>
      <p className="mt-2 text-sm leading-relaxed text-slate-900">{q.stem}</p>
      {q.options && (
        <ul className="mt-2 space-y-1 text-sm">
          {q.options.map((o) => (
            <li
              key={o}
              className={`rounded-lg border px-2 py-1 ${o === q.answer ? "border-green-300 bg-green-50 font-medium" : "border-slate-200"}`}
            >
              {o === q.answer ? "✓ " : ""}
              {o}
            </li>
          ))}
        </ul>
      )}
      <p className="mt-2 text-xs text-slate-700">
        <strong>Gabarito sugerido:</strong> {q.answer}
      </p>
      {q.solution && <p className="mt-1 text-xs text-slate-600">Resolução: {q.solution}</p>}
      {q.problems.length > 0 && (
        <ul className="mt-2 list-inside list-disc rounded-lg bg-red-50 p-2 text-xs text-red-900">
          {q.problems.map((p) => (
            <li key={p}>{p}</li>
          ))}
        </ul>
      )}
      {q.review_note && <p className="mt-1 text-xs text-slate-500">Nota: {q.review_note}</p>}
      {q.can_decide && (
        <div className="mt-3 flex flex-wrap gap-2">
          <Button onClick={() => onDecide("aprovado")}>Aprovar para o banco</Button>
          <JustifiedAction label="Rejeitar" onSubmit={(t) => onDecide("rejeitada", t)} />
        </div>
      )}
    </Card>
  );
}

function QuestionGenerator() {
  const nodes = useApi<ContentPackage[]>("/api/revisao/pacotes");
  const list = useApi<GeneratedQuestion[]>("/api/revisao/questoes/geradas");
  const [node, setNode] = useState("");
  const [count, setCount] = useState(3);
  const [level, setLevel] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  if ((nodes.loading && !nodes.data) || (list.loading && !list.data)) return <Spinner />;
  if (nodes.error || !nodes.data) return <ErrorBox message={nodes.error?.message ?? "Erro"} />;
  const selected = node || nodes.data[0]?.node.id || "";
  const generate = async () => {
    setBusy(true);
    setError(null);
    setMsg(null);
    try {
      const r = await api<GenerationResult>("/api/revisao/questoes/gerar", {
        method: "POST",
        body: { no: selected, quantidade: count, dificuldade: level ? Number(level) : null },
      });
      setMsg(`${r.items.length} rascunho(s) por ${r.provider}: ${r.in_review} em revisão, ${r.auto_rejected} reprovado(s) na verificação.`);
      await list.reload();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const decide = async (id: string, status: string, justificativa?: string) => {
    await api(`/api/revisao/questoes/geradas/${id}/decidir`, { method: "POST", body: { status, justificativa } });
    await list.reload();
  };
  const items = list.data ?? [];
  return (
    <div className="space-y-3">
      <p className="text-sm text-slate-600">
        O LLM escreve rascunhos com gabarito sugerido. O código confere formato, contas, gabarito e repetição; só os
        aprovados por você entram no banco e chegam aos alunos.
      </p>
      <Card>
        <div className="grid gap-3 sm:grid-cols-[1fr_auto_auto_auto] sm:items-end">
          <label className="text-sm">
            <span className="mb-1 block text-xs text-slate-500">Habilidade</span>
            <select
              className="w-full rounded-lg border border-slate-300 p-2 text-sm"
              value={selected}
              onChange={(e) => setNode(e.target.value)}
            >
              {nodes.data.map((p) => (
                <option key={p.node.id} value={p.node.id}>
                  {p.node.id} · {p.node.title}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            <span className="mb-1 block text-xs text-slate-500">Quantidade</span>
            <select className="rounded-lg border border-slate-300 p-2 text-sm" value={count} onChange={(e) => setCount(Number(e.target.value))}>
              {[1, 2, 3, 4, 5].map((n) => (
                <option key={n}>{n}</option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            <span className="mb-1 block text-xs text-slate-500">Nível</span>
            <select className="rounded-lg border border-slate-300 p-2 text-sm" value={level} onChange={(e) => setLevel(e.target.value)}>
              <option value="">Variado</option>
              {[1, 2, 3, 4, 5].map((n) => (
                <option key={n}>{n}</option>
              ))}
            </select>
          </label>
          <Button onClick={generate} disabled={busy || !selected}>
            {busy ? "Gerando…" : "Gerar rascunhos"}
          </Button>
        </div>
        {busy && <p className="mt-2 text-xs text-slate-500">Pode levar até 1–2 minutos se o modelo principal estiver sobrecarregado.</p>}
        {msg && <p className="mt-2 text-sm text-slate-700">{msg}</p>}
        {error && (
          <div className="mt-2">
            <ErrorBox message={error} />
          </div>
        )}
      </Card>
      {list.error && <ErrorBox message={list.error.message} />}
      <h2 className="font-semibold">Questões geradas ({items.filter((i) => i.status === "em_revisao").length} em revisão)</h2>
      {items.length === 0 && <p className="text-sm text-slate-600">Nenhuma questão gerada ainda.</p>}
      {items.map((q) => (
        <GeneratedCard key={q.id} q={q} onDecide={(status, note) => decide(q.id, status, note)} />
      ))}
    </div>
  );
}

function Packages() {
  const { data, error, loading, reload } = useApi<ContentPackage[]>("/api/revisao/pacotes");
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;
  const decide = async (node: string, status: string, justificativa?: string) => {
    await api(`/api/revisao/pacotes/${node}/decidir`, { method: "POST", body: { status, justificativa } });
    await reload();
  };
  return (
    <div className="space-y-2">
      <p className="text-sm text-slate-600">
        Pacote de conteúdo por habilidade. Um nó só é lançado com questões em 3 ou mais níveis de dificuldade.
      </p>
      {data.map((p) => (
        <Card key={p.node.id}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <CodeBadge code={p.node.id} />
              <span className="text-sm font-medium">{p.node.title}</span>
            </div>
            <span
              className={`rounded-full px-2 py-0.5 text-xs ${
                p.status === "aprovado" ? "bg-green-50 text-green-900" : p.status === "rejeitado" ? "bg-red-50 text-red-900" : "bg-slate-100"
              }`}
            >
              {p.status === "aprovado" ? "✓ aprovado" : p.status === "rejeitado" ? "✗ rejeitado" : "pendente"}
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-600">
            {p.coverage.questions} questões · níveis {p.coverage.levels.join(", ")} {p.coverage.launchable ? "· cobertura ok" : "· cobertura insuficiente"}
            {p.mapping_status === "a_validar" && " · mapeamento a validar"}
            {p.open_flags > 0 && ` · ⚑ ${p.open_flags} sinalização(ões)`}
          </p>
          {p.justification && <p className="mt-1 text-xs text-slate-500">Justificativa: {p.justification}</p>}
          <div className="mt-2 flex flex-wrap gap-2">
            {p.status !== "aprovado" && <Button onClick={() => decide(p.node.id, "aprovado")}>Aprovar pacote</Button>}
            {p.status !== "rejeitado" && <JustifiedAction label="Rejeitar pacote" onSubmit={(t) => decide(p.node.id, "rejeitado", t)} />}
          </div>
        </Card>
      ))}
    </div>
  );
}

function Proposals() {
  const { data, error, loading, reload } = useApi<GraphProposal[]>("/api/revisao/propostas");
  const [msg, setMsg] = useState<string | null>(null);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;
  const decide = async (id: string, status: string, justificativa?: string) => {
    await api(`/api/revisao/propostas/${id}/decidir`, { method: "POST", body: { status, justificativa } });
    await reload();
  };
  return (
    <div className="space-y-3">
      <p className="text-sm text-slate-600">
        Propostas do mantenedor do grafo (padrões dos diagnósticos) e do LLM. Nenhuma é aplicada ao grafo-base durante o
        protótipo; a decisão fica registrada.
      </p>
      <Button
        variant="secondary"
        onClick={async () => {
          const r = await api<{ from_diagnoses: number; from_llm: number }>("/api/revisao/propostas/gerar", { method: "POST" });
          setMsg(`${r.from_diagnoses} novas pelos diagnósticos e ${r.from_llm} pelo LLM.`);
          await reload();
        }}
      >
        Rodar o mantenedor agora
      </Button>
      {msg && <p className="text-sm text-slate-600">{msg}</p>}
      {data.length === 0 && <p className="text-sm text-slate-600">Nenhuma proposta.</p>}
      {data.map((p) => (
        <Card key={p.id}>
          <div className="text-sm">
            <strong>{p.prerequisite.title}</strong> <span className="text-slate-500">({p.prerequisite.id})</span> →{" "}
            <strong>{p.dependent.title}</strong> <span className="text-slate-500">({p.dependent.id})</span>
          </div>
          <div className="mt-1 text-xs text-slate-500">
            {p.proposed_by === "mantenedor_grafo" ? `Padrão em ${p.evidence_count} alunos` : `Sugerido por ${p.proposed_by}`}
            {p.cross_chapter && " · entre capítulos"} · {p.status}
            {p.status !== "pendente" && " · não aplicado (grafo fixo na PoC)"}
          </div>
          <p className="mt-2 text-sm text-slate-700">{p.rationale}</p>
          {p.review_note && <p className="mt-1 text-xs text-slate-500">Nota: {p.review_note}</p>}
          {p.status === "pendente" && (
            <div className="mt-2 flex flex-wrap gap-2">
              <Button onClick={() => decide(p.id, "aprovada")}>Aprovar</Button>
              <JustifiedAction label="Rejeitar" onSubmit={(t) => decide(p.id, "rejeitada", t)} />
            </div>
          )}
        </Card>
      ))}
    </div>
  );
}

const GAME: Record<string, string> = {
  reta_numerica: "Reta numérica",
  pares_memoria: "Pares de memória",
  balanca: "Balança",
  chuva_respostas: "Chuva de respostas",
  palavra_secreta: "Palavra secreta",
};

const FEATURE: Record<string, string> = {
  questao: "Questões",
  minijogo: "Minijogos",
  desbloqueio: "Conquistas",
  sequencia: "Sequência diária",
  revisao: "Seções de revisão",
  tarefa: "Tarefas de casa",
  nivelamento: "Nivelamento",
  avatar: "Troca de avatar",
};

function Metrics() {
  const { data, error, loading } = useApi<EngagementMetrics>("/api/metricas/engajamento");
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;
  return (
    <div className="space-y-4">
      <Card>
        <h2 className="font-semibold">Retenção semanal</h2>
        <p className="text-xs text-slate-500">Alunos com atividade na semana / alunos com consentimento ({data.students}).</p>
        <ul className="mt-2 space-y-2">
          {data.weekly_active.map((w) => (
            <li key={w.week_start}>
              <div className="mb-1 flex justify-between text-xs text-slate-600">
                <span>Semana de {new Date(w.week_start + "T12:00").toLocaleDateString("pt-BR")}</span>
                <span className="tabular-nums">
                  {w.active}/{w.total} · {Math.round(w.rate * 100)}%
                </span>
              </div>
              <MasteryBar value={w.rate} thresholds={false} />
            </li>
          ))}
        </ul>
      </Card>
      <Card>
        <h2 className="font-semibold">Popularidade dos recursos (últimos {data.days} dias)</h2>
        <ul className="mt-2 space-y-2">
          {data.features.map((f) => (
            <li key={f.feature}>
              <div className="mb-1 flex justify-between text-xs text-slate-600">
                <span>{FEATURE[f.feature] ?? f.feature}</span>
                <span className="tabular-nums">
                  {f.students} alunos · {f.events} eventos
                </span>
              </div>
              <MasteryBar value={data.students ? f.students / data.students : 0} thresholds={false} />
            </li>
          ))}
        </ul>
      </Card>
      <Card>
        <h2 className="font-semibold">Minijogos</h2>
        <table className="mt-2 w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-slate-500">
              <th className="py-1">Jogo</th>
              <th className="py-1 text-right">Partidas</th>
              <th className="py-1 text-right">Placar médio</th>
            </tr>
          </thead>
          <tbody>
            {data.games.map((g) => (
              <tr key={g.template_id} className="border-t border-slate-100">
                <td className="py-1">{GAME[g.template_id] ?? g.template_id}</td>
                <td className="py-1 text-right tabular-nums">{g.plays}</td>
                <td className="py-1 text-right tabular-nums">{Math.round(g.avg_score * 100)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
      <p className="text-xs text-slate-500">{data.caveat}</p>
    </div>
  );
}

export function ReviewerHome() {
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("fila");
  return (
    <div className="space-y-4">
      <div className="flex gap-1 rounded-xl bg-slate-200/70 p-1" role="tablist">
        {TABS.map((t) => (
          <button
            key={t.id}
            role="tab"
            aria-selected={tab === t.id}
            onClick={() => setTab(t.id)}
            className={`flex-1 rounded-lg py-2 text-sm font-semibold ${tab === t.id ? "bg-white shadow-sm" : "text-slate-600"}`}
          >
            {t.label}
          </button>
        ))}
      </div>
      {tab === "fila" && <Queue />}
      {tab === "questoes" && <QuestionGenerator />}
      {tab === "pacotes" && <Packages />}
      {tab === "propostas" && <Proposals />}
      {tab === "metricas" && <Metrics />}
    </div>
  );
}
