import { useState, type CSSProperties, type ReactNode } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../../auth";
import { ChapterRadar, RpgBars } from "../../components/charts";
import { IconBook, IconChevron, IconGame, IconPath } from "../../components/icons";
import { ChispaIcon, StudentAvatar } from "../../components/Marco";
import { ReportCard } from "../../components/ReportCard";
import { ReviewStepper } from "../../components/ReviewStepper";
import { BarFill, Card, ErrorBox, Spinner, TabPanel, Tabs } from "../../components/ui";
import { DISCIPLINES, pct, useApi, useCountUp } from "../../hooks";
import type { Dashboard, StudentHomework } from "../../types";

/** Entrada em sequência curta ao abrir a tela (index.css, .m-rise). */
const rise = (ms: number) => ({ "--d": `${ms}ms` }) as CSSProperties;

/** Número que conta de 0 até o valor ao abrir a tela (na hora, sob movimento reduzido). */
function CountUp({ value }: { value: number }) {
  const shown = useCountUp(value, 0, 900);
  return (
    <>
      <span aria-hidden>{shown}</span>
      <span className="sr-only">{value}</span>
    </>
  );
}

/** Botões do destaque: laranja (principal) e vidro claro (secundário), sobre o cobalto. */
const HERO_PRIMARY =
  "m-btn inline-flex items-center justify-center gap-2 rounded-xl bg-accent px-5 py-3 text-[0.9375rem] font-semibold text-accent-on shadow-sm hover:brightness-95 focus-visible:outline-white";
const HERO_SECONDARY =
  "m-btn inline-flex items-center justify-center rounded-xl bg-white/15 px-5 py-3 text-[0.9375rem] font-semibold text-white hover:bg-white/25 focus-visible:outline-white";

interface NextStep {
  eyebrow: string;
  title: string;
  detail: string;
  primary: { to: string; label: string };
  secondary?: { to: string; label: string };
}

function nextStep(data: Dashboard): NextStep | null {
  if (data.student.placement_status !== "concluido")
    return {
      eyebrow: "Antes de começar",
      title: "Faça o nivelamento",
      detail: `Um teste curto, a partir do ${data.student.grade}º ano, para saber por onde você começa. Ele não vale nota.`,
      primary: { to: "/aluno/nivelamento", label: "Fazer o nivelamento" },
    };
  if (data.review)
    return {
      eyebrow: "Revisão de base em andamento",
      title: `Antes de seguir em ${data.review.target.title}`,
      detail: "Você reforça as bases que faltaram. São poucas questões.",
      primary: { to: "/aluno/estudar", label: "Continuar a revisão" },
    };
  if (data.next_node)
    return {
      eyebrow: `Seu próximo passo · ${data.next_node.chapter}`,
      title: data.next_node.title,
      detail: "O Marco escolhe a próxima questão pelo que você já domina. Responda no seu ritmo.",
      primary: { to: "/aluno/estudar", label: "Continuar estudando" },
      secondary: { to: `/aluno/no/${data.next_node.id}`, label: "Ver explicação" },
    };
  return {
    eyebrow: "Trilha em dia",
    title: "Você está com tudo em dia",
    detail: "Aproveite para jogar uma partida ou revisar uma habilidade na trilha.",
    primary: { to: "/aluno/jogos", label: "Jogar um minijogo" },
    secondary: { to: "/aluno/trilhas/matematica", label: "Ver as trilhas" },
  };
}

/** Uma tarefa do dia: ícone, o que é, o detalhe e um selo de contagem. O cartão inteiro é o link. */
function TodoCard({
  to,
  icon,
  title,
  detail,
  count,
  tone,
}: {
  to: string;
  icon: ReactNode;
  title: string;
  detail: string;
  count?: number;
  tone: "accent" | "review" | "plain";
}) {
  const iconTone = {
    accent: "bg-accent text-accent-on",
    review: "bg-[#fab219] text-[#1c1406]",
    plain: "bg-primary-soft text-primary-ink",
  }[tone];
  return (
    <Link to={to} className="group block h-full rounded-2xl">
      <Card tone={tone === "accent" ? "warm" : "plain"} className="flex h-full items-center gap-4">
        <span aria-hidden className={`relative grid h-11 w-11 shrink-0 place-items-center rounded-xl ${iconTone}`}>
          {icon}
          {count ? (
            <span className="absolute -right-1.5 -top-1.5 grid h-5 min-w-5 place-items-center rounded-full bg-surface px-1 text-[0.6875rem] font-bold tabular-nums text-ink shadow-card">
              {count}
            </span>
          ) : null}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block font-semibold text-ink">{title}</span>
          <span className="block truncate text-sm text-ink-muted">{detail}</span>
        </span>
        <IconChevron size={18} className="shrink-0 text-ink-muted transition-transform group-hover:translate-x-0.5" />
      </Card>
    </Link>
  );
}

export default function Home() {
  const { me } = useAuth();
  const { data, error, loading } = useApi<Dashboard>(`/api/alunos/${me!.user.id}/painel`);
  const homework = useApi<StudentHomework[]>("/api/aluno/tarefas");
  const [discipline, setDiscipline] = useState(DISCIPLINES[0].id);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Não foi possível carregar o painel."} />;

  const firstName = data.student.name.split(" ")[0];
  const placementDone = data.student.placement_status === "concluido";
  const lvl = data.level;
  const levelProgress = lvl.xp_in_level / (lvl.xp_in_level + lvl.xp_to_next);
  const step = nextStep(data);

  const pendingHomework = (homework.data ?? []).filter((h) => h.answered < h.items);
  // Revisões: habilidades concluídas cujo domínio está caindo, por disciplina.
  const reviews = DISCIPLINES.map((d) => ({ ...d, count: data.states[d.id]?.concluido_enfraquecendo ?? 0 }));
  const reviewTotal = reviews.reduce((a, r) => a + r.count, 0);
  const reviewTarget = [...reviews].sort((a, b) => b.count - a.count)[0];
  const current = DISCIPLINES.find((d) => d.id === discipline) ?? DISCIPLINES[0];
  const chapters = data.chapters.filter((c) => c.discipline === current.id);
  const disciplineMastery = chapters.length ? chapters.reduce((a, c) => a + c.mastery, 0) / chapters.length : 0;

  return (
    <div className="mx-auto max-w-5xl space-y-8">
      {/* Destaque: o que fazer agora, com o botão principal. O progresso de jogo fica ao lado, compacto. */}
      <section
        aria-labelledby="passo-titulo"
        className="m-rise relative overflow-hidden rounded-3xl bg-primary text-white shadow-lift"
      >
        <div aria-hidden className="pointer-events-none absolute -right-20 -top-24 h-64 w-64 rounded-full bg-white/10" />
        <div className="relative grid gap-6 p-6 sm:p-8 lg:grid-cols-[minmax(0,1fr)_280px] lg:items-center lg:gap-10">
          {step && (
            <div className="min-w-0">
              <p className="text-sm text-white/85">Olá, {firstName}</p>
              <p className="mt-4 text-sm font-semibold text-white/85">{step.eyebrow}</p>
              <h1 id="passo-titulo" className="mt-1 text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">
                {step.title}
              </h1>
              <p className="mt-2 max-w-xl text-white/85">{step.detail}</p>
              <div className="mt-6 flex flex-col gap-2 sm:flex-row sm:flex-wrap">
                <Link to={step.primary.to} className={HERO_PRIMARY}>
                  {step.primary.label}
                  <IconChevron size={18} />
                </Link>
                {step.secondary && (
                  <Link to={step.secondary.to} className={HERO_SECONDARY}>
                    {step.secondary.label}
                  </Link>
                )}
              </div>
            </div>
          )}

          <Link
            to="/aluno/conquistas"
            className="m-btn block rounded-2xl bg-white/10 p-4 ring-1 ring-white/15 hover:bg-white/15"
            aria-label={`Nível ${lvl.level}, ${data.student.xp} Chispas: ver conquistas`}
          >
            <div className="flex items-center gap-3">
              <StudentAvatar value={data.avatar} size={48} className="rounded-full ring-2 ring-white/40" />
              <div className="min-w-0 flex-1 leading-tight">
                <p className="text-xl font-semibold">Nível {lvl.level}</p>
                <p className="mt-0.5 text-xs text-white/80">
                  <span aria-hidden>🔥 </span>
                  {data.streak} {data.streak === 1 ? "dia seguido" : "dias seguidos"}
                </p>
              </div>
              <IconChevron size={18} className="shrink-0 text-white/70" />
            </div>
            <div className="mt-4 h-2 w-full rounded-full bg-white/25">
              <BarFill value={levelProgress} className="bg-accent" />
            </div>
            <p className="mt-2 flex items-center gap-1.5 text-sm tabular-nums text-white/85">
              <ChispaIcon size={14} />
              <span>
                <strong className="font-semibold text-white">
                  <CountUp value={data.student.xp} />
                </strong>{" "}
                · faltam {lvl.xp_to_next} para o nível {lvl.level + 1}
              </span>
            </p>
          </Link>
        </div>
      </section>

      {data.review && (
        <Card tone="warm" className="m-rise relative overflow-hidden p-5 pl-6 sm:p-6 sm:pl-7" >
          <span aria-hidden className="absolute inset-y-0 left-0 w-1.5 bg-accent" />
          <h2 className="mb-3 text-sm font-semibold text-accent-ink">Etapas da revisão</h2>
          <ReviewStepper diagnosis={data.review} />
        </Card>
      )}

      {/* Para fazer: o que está pendente fora do estudo principal, sempre no mesmo lugar. */}
      <section aria-labelledby="fazer-titulo" className="m-rise" style={rise(80)}>
        <h2 id="fazer-titulo" className="section-mark mb-3 text-lg font-semibold text-ink">
          Para fazer
        </h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          <TodoCard
            to="/aluno/tarefas"
            icon={<IconBook />}
            tone={pendingHomework.length ? "accent" : "plain"}
            count={pendingHomework.length}
            title={
              pendingHomework.length === 0
                ? "Tarefas"
                : pendingHomework.length === 1
                  ? "1 tarefa de casa"
                  : `${pendingHomework.length} tarefas de casa`
            }
            detail={pendingHomework.length ? `${pendingHomework[0].title} · ${pendingHomework[0].teacher}` : "Nenhuma tarefa pendente"}
          />
          <TodoCard
            to={`/aluno/trilhas/${reviewTotal ? reviewTarget.id : "matematica"}`}
            icon={<IconPath />}
            tone={reviewTotal ? "review" : "plain"}
            count={reviewTotal}
            title={reviewTotal === 0 ? "Revisões" : reviewTotal === 1 ? "1 habilidade para revisar" : `${reviewTotal} habilidades para revisar`}
            detail={reviewTotal ? "Uma rodada rápida resolve" : "Tudo firme por enquanto"}
          />
          <TodoCard
            to="/aluno/jogos"
            icon={<IconGame />}
            tone="plain"
            title="Minijogos"
            detail="Partidas curtas com desafio"
          />
        </div>
      </section>

      {placementDone && (
        <section aria-label="Resumo do dia" className="m-rise" style={rise(140)}>
          <ReportCard studentId={me!.user.id} compact />
        </section>
      )}

      {/* Progresso: uma disciplina por vez, com o radar e as barras por capítulo. */}
      <section aria-labelledby="progresso-titulo" className="m-rise" style={rise(200)}>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <h2 id="progresso-titulo" className="section-mark text-lg font-semibold text-ink">
            Seu progresso
          </h2>
          <div className="w-full sm:w-80">
            <Tabs label="Disciplina" tabs={DISCIPLINES.map((d) => ({ id: d.id, label: d.title }))} value={discipline} onChange={setDiscipline} />
          </div>
        </div>
        <Card className="p-5 sm:p-6">
          <TabPanel id={current.id}>
            <div className="flex flex-wrap items-baseline justify-between gap-3">
              <p className="text-ink-muted">
                <span className="text-2xl font-semibold tabular-nums text-ink">{pct(disciplineMastery)}</span> de domínio médio em{" "}
                {current.title}
              </p>
              <Link to={`/aluno/trilhas/${current.id}`} className="text-sm font-semibold text-primary-ink underline-offset-4 hover:underline">
                Abrir a trilha de {current.title}
              </Link>
            </div>
            <div className="mt-4 grid grid-cols-1 items-center gap-6 md:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
              <ChapterRadar title={`Domínio por capítulo em ${current.title}`} chapters={chapters} />
              <RpgBars chapters={chapters} />
            </div>
          </TabPanel>
        </Card>
      </section>
    </div>
  );
}
