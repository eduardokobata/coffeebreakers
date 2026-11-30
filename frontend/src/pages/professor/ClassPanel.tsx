import { useMemo, useRef, useState, type RefObject } from "react";
import { Link, useParams } from "react-router-dom";

import { download } from "../../api";
import { MasteryHeatmap } from "../../components/Heatmap";
import { IconChevron } from "../../components/icons";
import { AvatarStack, StudentAvatar } from "../../components/Marco";
import { Badge, BarFill, Button, Card, CodeBadge, ErrorBox, PageHeader, Spinner, TabPanel, Tabs } from "../../components/ui";
import { pct, useApi } from "../../hooks";
import type { ClassDashboard, ClassStudentRow } from "../../types";

/*
 * Painel da turma, pensado para até 150 alunos: o topo resume o que pede ação, cada resumo
 * vira filtro da tabela, e o detalhe fica em abas ou recolhido. Nada de colunas em excesso.
 */

const PAGE = 25;

type Filter = "todos" | "risco" | "reforco" | "persistencia" | "inativos3" | "inativos5" | "nivelamento";
type Sort = "nome" | "inatividade" | "reforco" | "dominio" | "ritmo";

const daysAway = (s: ClassStudentRow) => s.days_since_last_activity ?? 999;

const FILTERS: { id: Filter; label: string; test: (s: ClassStudentRow) => boolean }[] = [
  { id: "todos", label: "Todos", test: () => true },
  { id: "risco", label: "Em risco sem reforço", test: (s) => s.at_risk },
  { id: "reforco", label: "Em reforço", test: (s) => s.remediation_nodes > 0 || Boolean(s.open_review) },
  { id: "persistencia", label: "Muitas tentativas", test: (s) => s.stuck.length > 0 },
  { id: "inativos3", label: "Sem estudar 3+ dias", test: (s) => daysAway(s) >= 3 },
  { id: "inativos5", label: "Sem estudar 5+ dias", test: (s) => daysAway(s) >= 5 },
  { id: "nivelamento", label: "Nivelamento pendente", test: (s) => s.placement_status !== "concluido" },
];

const SORTS: { id: Sort; label: string; cmp: (a: ClassStudentRow, b: ClassStudentRow) => number }[] = [
  { id: "nome", label: "Nome", cmp: (a, b) => a.name.localeCompare(b.name) },
  { id: "inatividade", label: "Mais tempo sem estudar", cmp: (a, b) => daysAway(b) - daysAway(a) },
  { id: "reforco", label: "Mais habilidades em reforço", cmp: (a, b) => b.remediation_nodes - a.remediation_nodes },
  { id: "dominio", label: "Menor domínio médio", cmp: (a, b) => a.mastery_avg - b.mastery_avg },
  { id: "ritmo", label: "Menos dias ativos na semana", cmp: (a, b) => a.active_days_week - b.active_days_week },
];

function lastActivity(days: number | null): { text: string; tone: "ok" | "warn" | "late" } {
  if (days === null) return { text: "Ainda não estudou", tone: "late" };
  if (days === 0) return { text: "Hoje", tone: "ok" };
  if (days === 1) return { text: "Ontem", tone: "ok" };
  return { text: `Há ${days} dias`, tone: days >= 5 ? "late" : days >= 3 ? "warn" : "ok" };
}

/** Cartão de resumo que também filtra a tabela. */
function Summary({
  value,
  label,
  detail,
  active,
  accent,
  onClick,
}: {
  value: string;
  label: string;
  detail?: string;
  active: boolean;
  accent?: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={`m-btn group flex h-full flex-col rounded-2xl border p-4 text-left shadow-card ${
        active ? "border-accent bg-accent-soft/70" : accent ? "border-accent/30 bg-surface" : "border-line/70 bg-surface"
      }`}
    >
      <span className={`font-display text-3xl font-semibold tabular-nums ${accent ? "text-accent-ink" : "text-ink"}`}>{value}</span>
      <span className="mt-1 text-sm font-medium text-ink">{label}</span>
      {detail && <span className="mt-0.5 text-xs text-ink-muted">{detail}</span>}
    </button>
  );
}

function WeekDots({ days }: { days: number }) {
  return (
    <span className="inline-flex items-center gap-1.5" title={`${days} de 7 dias com atividade`}>
      <span aria-hidden className="flex gap-0.5">
        {Array.from({ length: 7 }, (_, i) => (
          <span key={i} className={`h-3 w-1.5 rounded-full ${i < days ? "bg-primary" : "bg-line"}`} />
        ))}
      </span>
      <span className="text-xs tabular-nums text-ink-muted">{days}/7</span>
    </span>
  );
}

/* ---------- Lacunas ---------- */

function GapsSection({ data }: { data: ClassDashboard }) {
  const [tab, setTab] = useState<"habilidades" | "gargalos" | "reforco">("habilidades");
  const tabs = [
    { id: "habilidades", label: "Por habilidade", count: data.skills.length },
    { id: "gargalos", label: "Gargalos de pré-requisito", count: data.bottlenecks.length },
    { id: "reforco", label: "Reforço e diagnóstico", count: data.gaps.length },
  ] as const;
  return (
    <section aria-labelledby="lacunas" className="m-rise space-y-4">
      <div>
        <h2 id="lacunas" className="section-mark text-lg font-semibold text-ink">
          Lacunas
        </h2>
        <p className="mt-1 text-sm text-ink-muted">Onde a turma trava, em quantos alunos e por qual base.</p>
      </div>
      <Tabs label="Lacunas" tabs={tabs} value={tab} onChange={setTab} />
      <TabPanel id={tab}>

      {tab === "habilidades" &&
        (data.skills.length === 0 ? (
          <Card>
            <p className="text-ink-muted">Nenhuma habilidade liberada com domínio abaixo de {pct(data.thresholds.low)}.</p>
          </Card>
        ) : (
          <Card className="p-0">
            <p className="border-b border-line/70 px-5 py-3 text-xs text-ink-muted">
              Alunos com domínio abaixo de {pct(data.thresholds.low)} em habilidades já liberadas, da mais para a menos frequente.
            </p>
            <ol className="divide-y divide-line/70">
              {data.skills.map((sk) => (
                <li key={sk.id} className="grid gap-x-4 gap-y-2 px-5 py-3 sm:grid-cols-[minmax(0,1fr)_220px] sm:items-center">
                  <div className="min-w-0">
                    <div className="font-medium text-ink">{sk.title}</div>
                    <div className="mt-0.5 flex flex-wrap items-center gap-x-2 text-xs text-ink-muted">
                      <CodeBadge code={sk.id} /> {sk.chapter}
                    </div>
                  </div>
                  <div>
                    <div className="flex items-center justify-between text-xs">
                      <AvatarStack people={sk.people} max={5} size={22} />
                      <span className="tabular-nums text-ink-muted">
                        <strong className="text-ink">{sk.count}</strong> · {pct(sk.share)} da turma
                      </span>
                    </div>
                    <div className="mt-1.5 h-1.5 rounded-full bg-raised">
                      <BarFill value={sk.share} className={sk.share >= 0.3 ? "bg-accent" : "bg-primary"} />
                    </div>
                  </div>
                </li>
              ))}
            </ol>
          </Card>
        ))}

      {tab === "gargalos" &&
        (data.bottlenecks.length === 0 ? (
          <Card>
            <p className="text-ink-muted">Nenhum diagnóstico nos últimos 30 dias apontou uma base em comum.</p>
          </Card>
        ) : (
          <ul className="grid gap-3 lg:grid-cols-2">
            {data.bottlenecks.map((b) => (
              <li key={b.base.id}>
                <Card tone={b.count > 1 ? "warm" : "plain"} className="flex h-full flex-col gap-3 p-5">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="text-xs text-ink-muted">Base que falta</div>
                      <div className="font-semibold text-ink">{b.base.title}</div>
                      <div className="text-xs text-ink-muted">
                        <CodeBadge code={b.base.id} /> {b.base.chapter}
                      </div>
                    </div>
                    <span className="shrink-0 rounded-full bg-surface px-2.5 py-0.5 text-sm font-semibold tabular-nums text-ink shadow-card">
                      {b.count} {b.count === 1 ? "aluno" : "alunos"}
                    </span>
                  </div>
                  <div className="text-sm text-ink-muted">
                    <span aria-hidden>↳ </span>trava {b.targets.map((t) => t.title).join(", ")}
                    {b.cross_chapter && (
                      <span className="ml-2 align-middle">
                        <Badge tone="primary">entre capítulos</Badge>
                      </span>
                    )}
                  </div>
                  <div className="mt-auto flex flex-wrap items-center gap-x-3 gap-y-1">
                    <AvatarStack people={b.people} max={6} size={26} />
                    <span className="text-sm text-ink-muted">{b.people.map((p) => p.name).join(", ")}</span>
                  </div>
                </Card>
              </li>
            ))}
          </ul>
        ))}

      {tab === "reforco" &&
        (data.gaps.length === 0 ? (
          <Card>
            <p className="text-ink-muted">Nenhuma lacuna recorrente nos últimos 30 dias.</p>
          </Card>
        ) : (
          <ul className="grid gap-3 lg:grid-cols-2">
            {data.gaps.map((g) => (
              <li key={g.node_id}>
                <Card className="flex h-full flex-col gap-3 p-5">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="font-semibold text-ink">{g.title}</div>
                      <div className="text-xs text-ink-muted">
                        <CodeBadge code={g.node_id} /> {g.chapter}
                      </div>
                    </div>
                    <span className="shrink-0 text-sm font-semibold tabular-nums text-ink">
                      {g.count} {g.count === 1 ? "aluno" : "alunos"}
                    </span>
                  </div>
                  <div className="mt-auto flex flex-wrap items-center gap-x-3 gap-y-1">
                    <AvatarStack people={g.people} max={6} size={26} />
                    <span className="text-sm text-ink-muted">{g.students.join(", ")}</span>
                  </div>
                  <p className="text-xs text-ink-muted">
                    {g.in_remediation} em reforço · {g.from_diagnosis} {g.from_diagnosis === 1 ? "apontado" : "apontados"} pelo diagnóstico
                  </p>
                </Card>
              </li>
            ))}
          </ul>
        ))}
      </TabPanel>
    </section>
  );
}

/* ---------- Alunos ---------- */

function StudentsSection({
  data,
  filter,
  setFilter,
  anchor,
}: {
  data: ClassDashboard;
  filter: Filter;
  setFilter: (f: Filter) => void;
  anchor: RefObject<HTMLElement>;
}) {
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<Sort>("nome");
  const [limit, setLimit] = useState(PAGE);
  const counts = useMemo(
    () => Object.fromEntries(FILTERS.map((f) => [f.id, data.students.filter(f.test).length])) as Record<Filter, number>,
    [data.students],
  );
  const rows = useMemo(() => {
    const test = FILTERS.find((f) => f.id === filter)!.test;
    const cmp = SORTS.find((s) => s.id === sort)!.cmp;
    const q = query.trim().toLocaleLowerCase("pt-BR");
    return data.students.filter((s) => test(s) && (!q || s.name.toLocaleLowerCase("pt-BR").includes(q))).sort(cmp);
  }, [data.students, filter, sort, query]);
  const shown = rows.slice(0, limit);

  return (
    <section ref={anchor} aria-labelledby="alunos" className="m-rise scroll-mt-24 space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 id="alunos" className="section-mark text-lg font-semibold text-ink">
            Alunos
          </h2>
          <p className="mt-1 text-sm text-ink-muted">Filtre, ordene ou busque pelo nome. Clique no aluno para ver o detalhe.</p>
        </div>
        <div className="flex w-full flex-wrap gap-2 sm:w-auto">
          <label className="min-w-0 flex-1 sm:w-56 sm:flex-none">
            <span className="sr-only">Buscar aluno pelo nome</span>
            <input
              type="search"
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setLimit(PAGE);
              }}
              placeholder="Buscar aluno"
              className="w-full rounded-xl border border-line bg-surface px-3 py-2 text-sm text-ink placeholder:text-ink-muted focus:border-primary focus:outline-none focus:ring-4 focus:ring-primary/15"
            />
          </label>
          <label className="flex items-center gap-2 text-sm text-ink-muted">
            <span className="sr-only sm:not-sr-only">Ordenar</span>
            <select
              value={sort}
              onChange={(e) => setSort(e.target.value as Sort)}
              className="rounded-xl border border-line bg-surface px-3 py-2 text-sm text-ink focus:border-primary focus:outline-none focus:ring-4 focus:ring-primary/15"
            >
              {SORTS.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.label}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      <div className="flex flex-wrap gap-2" role="group" aria-label="Filtrar alunos">
        {FILTERS.map((f) => (
          <button
            key={f.id}
            type="button"
            aria-pressed={filter === f.id}
            onClick={() => {
              setFilter(f.id);
              setLimit(PAGE);
            }}
            className={`rounded-full border px-3 py-1.5 text-sm font-medium transition-colors ${
              filter === f.id ? "border-accent bg-accent-soft text-accent-ink" : "border-line text-ink-muted hover:text-ink"
            }`}
          >
            {f.label} <span className="tabular-nums opacity-80">{counts[f.id]}</span>
          </button>
        ))}
      </div>

      <div className="overflow-hidden rounded-2xl border border-line/70 bg-surface shadow-card">
        <table className="w-full text-sm">
          <thead className="hidden md:table-header-group">
            <tr className="border-b border-line/70 text-left text-xs text-ink-muted">
              <th className="px-4 py-3 font-medium">Aluno</th>
              <th className="w-44 px-4 py-3 font-medium">Domínio médio</th>
              <th className="px-4 py-3 text-right font-medium">Em reforço</th>
              <th className="px-4 py-3 font-medium">Semana</th>
              <th className="px-4 py-3 font-medium">Última atividade</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line/70">
            {shown.map((s) => {
              const last = lastActivity(s.days_since_last_activity);
              return (
                <tr key={s.id} className="group flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 transition-colors hover:bg-raised/60 md:table-row md:p-0">
                  <td className="w-full md:w-auto md:px-4 md:py-3">
                    <Link to={`/professor/alunos/${s.id}`} className="flex items-center gap-3">
                      <StudentAvatar value={s.avatar} size={38} />
                      <span className="min-w-0">
                        <span className="block font-medium text-ink group-hover:text-primary-ink">{s.name}</span>
                        <span className="mt-0.5 flex flex-wrap gap-1">
                          {s.at_risk && <Badge tone="accent">Em risco</Badge>}
                          {s.open_review && <Badge tone="primary">Revisão de base</Badge>}
                          {s.stuck[0] && (
                            <Badge>
                              {s.stuck[0].attempts} tentativas em {s.stuck[0].title}
                            </Badge>
                          )}
                          {s.placement_status !== "concluido" && <Badge>Nivelamento pendente</Badge>}
                        </span>
                      </span>
                    </Link>
                  </td>
                  <td className="w-40 md:w-44 md:px-4 md:py-3">
                    <div className="flex items-center gap-2">
                      <div className="h-1.5 flex-1 rounded-full bg-raised">
                        <BarFill value={s.mastery_avg} className={s.mastery_avg < data.thresholds.low ? "bg-accent" : "bg-primary"} />
                      </div>
                      <span className="w-9 text-right text-xs font-semibold tabular-nums text-ink">{pct(s.mastery_avg)}</span>
                    </div>
                  </td>
                  <td className="text-ink-muted md:px-4 md:py-3 md:text-right">
                    <span className={`font-semibold tabular-nums ${s.remediation_nodes ? "text-accent-ink" : "text-ink"}`}>{s.remediation_nodes}</span>
                    <span className="md:hidden"> em reforço</span>
                  </td>
                  <td className="md:px-4 md:py-3">
                    <WeekDots days={s.active_days_week} />
                  </td>
                  <td
                    className={`whitespace-nowrap md:px-4 md:py-3 ${
                      last.tone === "late" ? "font-medium text-accent-ink" : last.tone === "warn" ? "text-ink" : "text-ink-muted"
                    }`}
                  >
                    {last.text}
                  </td>
                </tr>
              );
            })}
            {rows.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-ink-muted">
                  Nenhum aluno neste filtro.
                </td>
              </tr>
            )}
          </tbody>
        </table>
        {rows.length > PAGE && (
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line/70 px-4 py-3 text-sm text-ink-muted">
            <span>
              Mostrando {shown.length} de {rows.length}
            </span>
            {shown.length < rows.length && (
              <Button variant="secondary" onClick={() => setLimit((l) => l + PAGE)}>
                Mostrar mais {Math.min(PAGE, rows.length - shown.length)}
              </Button>
            )}
          </div>
        )}
      </div>
    </section>
  );
}

/* ---------- Ritmo e status ---------- */

function RhythmSection({ data }: { data: ClassDashboard }) {
  const n = data.class.consented || 1;
  const maxBucket = Math.max(1, ...data.regularity.map((r) => r.students));
  const ha = data.homework_adherence;
  const st = data.status;
  return (
    <section aria-labelledby="ritmo" className="m-rise space-y-4">
      <h2 id="ritmo" className="section-mark text-lg font-semibold text-ink">
        Ritmo da turma
      </h2>
      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="p-5">
          <h3 className="font-semibold text-ink">Regularidade na semana</h3>
          <p className="mt-0.5 text-xs text-ink-muted">Alunos por número de dias com atividade nos últimos 7 dias.</p>
          <div className="mt-4 flex h-32 items-end gap-3" role="img" aria-label={data.regularity.map((r) => `${r.label} dias: ${r.students}`).join("; ")}>
            {data.regularity.map((r) => (
              <div key={r.label} className="flex flex-1 flex-col items-center gap-1.5">
                <span className="text-sm font-semibold tabular-nums text-ink">{r.students}</span>
                <div
                  className={`w-full rounded-t-lg ${r.label === "0" ? "bg-accent/80" : r.label === "1-2" ? "bg-primary/45" : "bg-primary"}`}
                  style={{ height: `${Math.max(6, (r.students / maxBucket) * 80)}px` }}
                />
                <span className="text-xs text-ink-muted">{r.label === "0" ? "nenhum" : `${r.label} dias`}</span>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="font-semibold text-ink">Adesão às tarefas</h3>
          {ha.rate === null ? (
            <p className="mt-2 text-sm text-ink-muted">Nenhuma tarefa atribuída a esta turma ainda.</p>
          ) : (
            <>
              <p className="mt-2 font-display text-3xl font-semibold tabular-nums text-ink">{pct(ha.rate)}</p>
              <p className="text-xs text-ink-muted">
                {ha.completed} de {ha.assigned} entregas concluídas
                {ha.overdue > 0 && ` · ${ha.overdue} ${ha.overdue === 1 ? "tarefa vencida" : "tarefas vencidas"} com pendências`}
              </p>
              <ul className="mt-4 space-y-3">
                {data.homeworks.slice(0, 4).map((h) => (
                  <li key={h.id}>
                    <Link to={`/professor/tarefas/${h.id}`} className="block text-sm hover:text-primary-ink">
                      <span className="flex justify-between gap-2">
                        <span className="truncate text-ink">{h.title}</span>
                        <span className="shrink-0 tabular-nums text-ink-muted">
                          {h.completed}/{h.targets}
                        </span>
                      </span>
                      <span className="mt-1 block h-1.5 rounded-full bg-raised">
                        <BarFill value={h.targets ? h.completed / h.targets : 0} className="bg-accent" />
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </>
          )}
        </Card>

        <Card className="p-5">
          <h3 className="font-semibold text-ink">Nivelamento e autorização</h3>
          <dl className="mt-3 space-y-2.5 text-sm">
            {[
              ["Nivelamento concluído", st.placement_done, n],
              ["Nivelamento pendente", st.placement_pending, n],
              ["WhatsApp vinculado", st.whatsapp_linked, n],
            ].map(([label, value, total]) => (
              <div key={label as string} className="flex items-center justify-between gap-3">
                <dt className="text-ink-muted">{label}</dt>
                <dd className="font-semibold tabular-nums text-ink">
                  {value} <span className="font-normal text-ink-muted">de {total}</span>
                </dd>
              </div>
            ))}
            <div className="border-t border-line/70 pt-2.5">
              <dt className="flex items-center justify-between gap-3 text-ink-muted">
                Aguardando autorização do responsável
                <span className={`font-semibold tabular-nums ${st.consent_pending ? "text-accent-ink" : "text-ink"}`}>{st.consent_pending}</span>
              </dt>
              {st.consent_pending_names.length > 0 && <dd className="mt-1 text-xs text-ink-muted">{st.consent_pending_names.join(", ")}</dd>}
            </div>
          </dl>
        </Card>
      </div>
    </section>
  );
}

/* ---------- Domínio por capítulo ---------- */

function ChaptersSection({ data }: { data: ClassDashboard }) {
  return (
    <section aria-labelledby="capitulos" className="m-rise space-y-4">
      <div>
        <h2 id="capitulos" className="section-mark text-lg font-semibold text-ink">
          Domínio por capítulo
        </h2>
        <p className="mt-1 text-sm text-ink-muted">
          A faixa vai do menor ao maior domínio da turma e o traço marca a média: uma média alta com faixa longa esconde quem
          está ficando para trás.
        </p>
      </div>
      <Card className="p-5">
        <ul className="space-y-4">
          {data.chapters.map((c) => (
            <li key={c.id} className="grid gap-x-6 gap-y-1.5 sm:grid-cols-[180px_minmax(0,1fr)_auto] sm:items-center">
              <span className="text-sm font-medium text-ink">{c.title}</span>
              <div className="relative h-3 rounded-full bg-raised" aria-hidden>
                <span className="absolute inset-y-0 left-1/2 w-px bg-line" />
                <span
                  className="absolute inset-y-0 rounded-full bg-primary/25"
                  style={{ left: `${c.min * 100}%`, width: `${Math.max(1, (c.max - c.min) * 100)}%` }}
                />
                <span className="absolute -inset-y-1 w-1 rounded-full bg-primary" style={{ left: `calc(${c.class_mastery * 100}% - 2px)` }} />
              </div>
              <span className="text-xs tabular-nums text-ink-muted sm:text-right">
                {pct(c.min)} · <strong className="text-ink">{pct(c.class_mastery)}</strong> · {pct(c.max)}
                {c.below_low > 0 && <span className="ml-1.5 font-medium text-accent-ink">{c.below_low} abaixo de 50%</span>}
              </span>
            </li>
          ))}
        </ul>
      </Card>
      <details className="group rounded-2xl border border-line/70 bg-surface shadow-card" open={data.students.length <= 30}>
        <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-5 py-4 font-medium text-ink [&::-webkit-details-marker]:hidden">
          Mapa aluno por capítulo
          <IconChevron size={18} className="text-ink-muted transition-transform group-open:rotate-90" />
        </summary>
        <div className="border-t border-line/70 p-3 sm:p-4">
          <MasteryHeatmap data={data} studentLink={(sid) => `/professor/alunos/${sid}`} />
        </div>
      </details>
    </section>
  );
}

export function ClassPanel() {
  const { id } = useParams();
  const { data, error, loading } = useApi<ClassDashboard>(`/api/professor/turmas/${id}/painel`);
  const [filter, setFilter] = useState<Filter>("todos");
  const table = useRef<HTMLElement>(null);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message="Não foi possível carregar o painel da turma." />;

  const n = data.class.consented;
  const risk = data.students.filter((s) => s.at_risk).length;
  const away5 = data.students.filter((s) => daysAway(s) >= 5).length;
  const regular = data.students.filter((s) => s.active_days_week >= 3).length;
  const stuck = data.students.filter((s) => s.stuck.length > 0).length;
  const focus = (f: Filter) => {
    setFilter((cur) => (cur === f ? "todos" : f));
    table.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return (
    <div className="space-y-8">
      <Link to="/professor" className="inline-flex items-center gap-1 text-sm font-medium text-primary-ink hover:underline">
        <IconChevron size={14} className="rotate-180" /> Turmas
      </Link>

      <div className="m-rise space-y-5">
        <PageHeader
          title={`Turma ${data.class.name}`}
          description={`${data.class.grade}º ano · ${n} ${n === 1 ? "aluno autorizado" : "alunos autorizados"}`}
          action={
            <div className="flex flex-wrap gap-2">
              <Link to="/professor/tarefas/nova">
                <Button>Nova tarefa</Button>
              </Link>
              <Button variant="secondary" onClick={() => download(`/api/professor/turmas/${data.class.id}/relatorio.pdf`, "turma.pdf")}>
                Baixar relatório (PDF)
              </Button>
            </div>
          }
        />
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <Summary
            value={String(risk)}
            label="Em risco sem reforço"
            detail={`Domínio abaixo de ${pct(data.thresholds.intermediate)}, ainda fora do reforço`}
            accent={risk > 0}
            active={filter === "risco"}
            onClick={() => focus("risco")}
          />
          <Summary
            value={String(away5)}
            label="Sem estudar há 5+ dias"
            detail={`${data.students.filter((s) => daysAway(s) >= 3).length} há 3 dias ou mais`}
            accent={away5 > 0}
            active={filter === "inativos5"}
            onClick={() => focus("inativos5")}
          />
          <Summary
            value={String(stuck)}
            label="Muitas tentativas sem avançar"
            detail={`${data.thresholds.stuck_attempts}+ tentativas no mesmo conteúdo em 30 dias`}
            active={filter === "persistencia"}
            onClick={() => focus("persistencia")}
          />
          <Summary
            value={`${regular}/${n}`}
            label="Prática regular"
            detail="3 dias ou mais com atividade nesta semana"
            active={false}
            onClick={() => {
              setFilter("todos");
              document.getElementById("ritmo")?.scrollIntoView({ behavior: "smooth", block: "start" });
            }}
          />
        </div>
      </div>

      <StudentsSection data={data} filter={filter} setFilter={setFilter} anchor={table} />
      <GapsSection data={data} />
      <RhythmSection data={data} />
      <ChaptersSection data={data} />
    </div>
  );
}
