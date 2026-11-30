import type { CSSProperties, ReactNode } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../../auth";
import { ChapterRadar, RpgBars } from "../../components/charts";
import { IconBook, IconChevron, IconGame } from "../../components/icons";
import { ChispaIcon, StudentAvatar } from "../../components/Marco";
import { ReportCard } from "../../components/ReportCard";
import { ReviewStepper } from "../../components/ReviewStepper";
import { BarFill, Button, Card, ErrorBox, Spinner } from "../../components/ui";
import { DISCIPLINES, useApi, useCountUp } from "../../hooks";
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

/** Atalho compacto para outra área do aluno (Tarefas, Jogos). */
function Shortcut({ to, icon, title, detail, accent }: { to: string; icon: ReactNode; title: string; detail: string; accent?: boolean }) {
  return (
    <Link to={to} className="group block">
      <Card tone={accent ? "warm" : "plain"} className="flex items-center gap-4">
        <span
          aria-hidden
          className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl ${
            accent ? "bg-accent text-accent-on" : "bg-primary-soft text-primary-ink"
          }`}
        >
          {icon}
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
  const pendingHomework = (homework.data ?? []).filter((h) => h.answered < h.items);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Não foi possível carregar o painel."} />;

  const firstName = data.student.name.split(" ")[0];
  const placementDone = data.student.placement_status === "concluido";
  const lvl = data.level;
  const levelProgress = lvl.xp_in_level / (lvl.xp_in_level + lvl.xp_to_next);

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      {/* Nível e Chispas: o painel começa pelo progresso do próprio aluno. */}
      <section
        aria-labelledby="nivel-titulo"
        className="m-rise relative overflow-hidden rounded-3xl bg-primary px-5 py-6 text-white shadow-lift sm:px-8 sm:py-7"
      >
        <div aria-hidden className="pointer-events-none absolute -right-16 -top-20 h-56 w-56 rounded-full bg-white/10" />
        <div className="relative flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-sm text-white/85">Olá, {firstName}</p>
            <h1 id="nivel-titulo" className="mt-1 text-4xl font-semibold tracking-tight">
              Nível {lvl.level}
            </h1>
          </div>
          <Link
            to="/aluno/conquistas"
            className="m-btn flex items-center gap-3 rounded-2xl bg-white/15 py-2 pl-2 pr-4 text-sm font-semibold hover:bg-white/25"
          >
            <StudentAvatar value={data.avatar} size={44} className="rounded-full ring-2 ring-white/40" />
            <span className="leading-tight">
              <span className="block">Conquistas</span>
              <span className="block text-xs font-medium text-white/80">
                🔥 {data.streak} {data.streak === 1 ? "dia seguido" : "dias seguidos"}
              </span>
            </span>
          </Link>
        </div>
        <div className="relative mt-6">
          <div className="h-2.5 w-full rounded-full bg-white/25">
            <BarFill value={levelProgress} className="bg-accent" />
          </div>
          <p className="mt-2 flex flex-wrap items-center gap-x-1.5 text-sm text-white/85 tabular-nums">
            <ChispaIcon size={15} />
            <span>
              <strong className="font-semibold text-white">
                <CountUp value={data.student.xp} /> Chispas
              </strong> · faltam {lvl.xp_to_next} Chispas para o
              nível {lvl.level + 1}
            </span>
          </p>
          <p className="mt-1 text-xs text-white/70">
            Chispas animam a jornada e liberam skins do Marcobô. Seu domínio sobe acertando questões.
          </p>
        </div>
      </section>

      {/* Um único próximo passo em destaque. */}
      <div className="m-rise" style={rise(80)}>
        {!placementDone ? (
          <Card tone="warm" className="p-5 sm:p-6">
            <h2 className="text-xl font-semibold text-ink">Antes de começar: o nivelamento</h2>
            <p className="mt-1 max-w-xl text-ink-muted">
              Um teste curto, a partir do {data.student.grade}º ano, para saber por onde você começa. Ele não vale nota.
            </p>
            <Link to="/aluno/nivelamento">
              <Button className="mt-4">Fazer o nivelamento</Button>
            </Link>
          </Card>
        ) : data.review ? (
          <Card tone="warm" className="relative overflow-hidden p-5 pl-6 sm:p-6 sm:pl-7">
            <span aria-hidden className="absolute inset-y-0 left-0 w-1.5 bg-accent" />
            <p className="text-sm font-medium text-accent-ink">Revisão de base em andamento</p>
            <h2 className="mt-1 text-xl font-semibold text-ink">Antes de seguir em {data.review.target.title}</h2>
            <p className="mt-1 max-w-2xl text-ink-muted">Você reforça as bases que faltaram. São poucas questões.</p>
            <div className="mt-4">
              <ReviewStepper diagnosis={data.review} />
            </div>
            <Link to="/aluno/estudar">
              <Button className="mt-5">Continuar revisão</Button>
            </Link>
          </Card>
        ) : data.next_node ? (
          <Card tone="cobalt" className="p-5 sm:p-6">
            <p className="text-sm font-medium text-primary-ink">Próximo passo · {data.next_node.chapter}</p>
            <h2 className="mt-1 text-xl font-semibold text-ink">{data.next_node.title}</h2>
            <div className="mt-4 flex flex-wrap gap-2">
              <Link to="/aluno/estudar">
                <Button>Continuar estudando</Button>
              </Link>
              <Link to={`/aluno/no/${data.next_node.id}`}>
                <Button variant="secondary">Ver explicação</Button>
              </Link>
            </div>
          </Card>
        ) : null}
      </div>

      <div className="m-rise grid grid-cols-1 gap-4 lg:grid-cols-[1.5fr_1fr]" style={rise(160)}>
        {placementDone ? <ReportCard studentId={me!.user.id} compact /> : <div className="hidden lg:block" />}
        <div className="space-y-3">
          <Shortcut
            to="/aluno/tarefas"
            icon={<IconBook />}
            accent={pendingHomework.length > 0}
            title={
              pendingHomework.length === 0
                ? "Tarefas"
                : pendingHomework.length === 1
                  ? "1 tarefa para fazer"
                  : `${pendingHomework.length} tarefas para fazer`
            }
            detail={
              pendingHomework.length > 0
                ? `${pendingHomework[0].title} · ${pendingHomework[0].teacher}`
                : "Nenhuma tarefa pendente"
            }
          />
          <Shortcut to="/aluno/jogos" icon={<IconGame />} title="Minijogos" detail="Reta numérica, balança, palavra secreta e mais" />
        </div>
      </div>

      {DISCIPLINES.map((d, i) => {
        const chapters = data.chapters.filter((c) => c.discipline === d.id);
        return (
          <div key={d.id} className="m-rise" style={rise(220 + i * 60)}>
          <Card className="p-5 sm:p-6">
            <div className="flex items-center justify-between gap-3">
              <h2 className="section-mark text-xl font-semibold text-ink">{d.title}</h2>
              <Link to={`/aluno/trilhas/${d.id}`} className="text-sm font-semibold text-primary-ink hover:underline">
                Ver trilha
              </Link>
            </div>
            <div className="mt-2 grid grid-cols-1 items-center gap-6 md:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
              <ChapterRadar title={`Domínio por capítulo em ${d.title}`} chapters={chapters} />
              <RpgBars chapters={chapters} />
            </div>
          </Card>
          </div>
        );
      })}
    </div>
  );
}
