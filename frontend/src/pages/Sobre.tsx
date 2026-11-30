import type { CSSProperties, ReactNode } from "react";
import { Link } from "react-router-dom";

import { GamesScene, TeacherScene, WhatsAppScene } from "../components/demos";
import { MarcoAvatar, SKIN_INFO, type SkinId, type Variant } from "../components/Marco";
import { PublicLayout } from "../components/PublicLayout";

const ROLES = [
  { role: "Aluno", does: "Estuda pelo WhatsApp ou pelo app: questões, revisões, tarefas da turma e minijogos." },
  { role: "Responsável", does: "Autoriza o uso, cadastra o WhatsApp do filho e acompanha o progresso e os relatórios." },
  { role: "Professor", does: "Cadastra alunos, acompanha as turmas, passa tarefas e revisa o conteúdo antes de chegar à sala." },
  { role: "Equipe da escola", does: "Monta as turmas, define professores, aloca os alunos e acompanha o uso na escola." },
];

/** Uma cena: texto de um lado, balões do outro; `flip` inverte no desktop para dar ritmo. */
function Scene({ id, title, children, visual, flip }: { id: string; title: string; children: ReactNode; visual: ReactNode; flip?: boolean }) {
  return (
    <section aria-labelledby={id} className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-14 sm:px-6 lg:grid-cols-12 lg:gap-12 lg:py-20">
      <div className={`lg:col-span-5 ${flip ? "lg:order-2 lg:col-start-8" : ""}`}>
        <h2 id={id} className="text-2xl font-semibold text-ink sm:text-[2rem] sm:leading-tight">
          {title}
        </h2>
        <div className="mt-4 space-y-4 text-[1.0625rem] leading-relaxed text-ink-muted">{children}</div>
      </div>
      <div className={`lg:col-span-6 ${flip ? "lg:order-1 lg:col-start-1" : "lg:col-start-7"}`}>{visual}</div>
    </section>
  );
}

export default function Sobre() {
  return (
    <PublicLayout>
      <section className="mx-auto grid max-w-6xl gap-8 px-4 pb-10 pt-12 sm:px-6 lg:grid-cols-12 lg:items-end lg:pb-14 lg:pt-20">
        <h1 className="m-rise text-balance text-4xl font-semibold leading-[1.05] text-ink sm:text-6xl lg:col-span-7">
          Sobre o Marco
        </h1>
        <p className="m-rise max-w-xl text-lg leading-relaxed text-ink-muted lg:col-span-5" style={{ "--d": "90ms" } as CSSProperties}>
          Um app de estudo de Matemática e Língua Portuguesa para o Ensino Fundamental I e II. O aluno estuda pelo WhatsApp,
          no celular que já usa; a família e a escola acompanham pelo painel.
        </p>
      </section>

      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <hr className="border-line" />
      </div>

      <Scene id="cena-whatsapp" title="Estudo pelo WhatsApp" visual={<WhatsAppScene />}>
        <p>
          Nada para instalar. Com o número vinculado, o aluno manda COMEÇAR e recebe uma questão por vez. A correção vem na
          hora, e a próxima questão já leva essa resposta em conta.
        </p>
        <p>Se ele precisar parar no meio, envia PARAR; ao voltar, retoma a mesma questão.</p>
      </Scene>

      <div className="bg-surface/60 dark:bg-surface/50">
        <Scene id="cena-professor" title="O que o professor vê" visual={<TeacherScene />} flip>
          <p>
            O painel da turma junta os erros por habilidade e mostra de onde vem a dificuldade. Quando um aluno erra
            equações, o Marco verifica as bases anteriores e aponta a que falta.
          </p>
          <p>A revisão entra sozinha no estudo do aluno. O professor decide se quer reforçar em sala ou com uma tarefa pelo Marco.</p>
        </Scene>
      </div>

      <Scene id="cena-jogos" title="Minijogos no Marco" visual={<GamesScene />}>
        <p>
          Reta numérica, pares de memória, balança, chuva de respostas e palavra secreta. Cada jogo treina uma habilidade
          e abre quando o aluno chega nela.
        </p>
        <p>
          No fim de cada partida vem um desafio com uma questão do banco curado, que conta para o domínio como qualquer
          outra resposta.
        </p>
      </Scene>

      <section aria-labelledby="mascote-titulo" className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-14 sm:px-6 lg:grid-cols-12 lg:gap-12 lg:py-20">
        <div className="lg:col-span-5">
          <h2 id="mascote-titulo" className="text-2xl font-semibold text-ink sm:text-[2rem] sm:leading-tight">
            Conheça o Marcobô
          </h2>
          <div className="mt-4 space-y-4 text-[1.0625rem] leading-relaxed text-ink-muted">
            <p>
              O Marcobô é um robozinho curioso de cabeça azul e antena com bandeirinha laranja. Ele não sabe ficar parado: a
              cada questão certa solta umas Chispas e já quer saber qual é a próxima.
            </p>
            <p>
              Ele também adora trocar de roupa. Com as Chispas que o aluno junta estudando e fazendo as tarefas, liberam
              skins como Astronauta, Karateca e Cientista.
            </p>
          </div>
        </div>
        <ul className="grid grid-cols-2 gap-4 sm:grid-cols-4 lg:col-span-6 lg:col-start-7 lg:grid-cols-2" aria-label="Algumas skins do Marcobô">
          {(
            [
              ["classico", "p"],
              ["astronauta", "f"],
              ["karateca", "p"],
              ["cientista", "f"],
            ] as [SkinId, Variant][]
          ).map(([s, v]) => (
            <li key={s + v} className="flex flex-col items-center gap-2 rounded-3xl bg-surface p-4 text-center shadow-card">
              <MarcoAvatar skin={s} variant={v} size={104} />
              <span className="text-sm font-semibold text-ink">
                {SKIN_INFO[s].name}
              </span>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="papeis-titulo" className="border-y border-line/70">
        <div className="mx-auto grid max-w-6xl gap-10 px-4 py-14 sm:px-6 lg:grid-cols-12 lg:py-20">
          <div className="lg:col-span-4">
            <h2 id="papeis-titulo" className="text-2xl font-semibold text-ink sm:text-[2rem] sm:leading-tight">
              Quem faz o quê
            </h2>
            <p className="mt-3 text-[1.0625rem] text-ink-muted">Cada cargo vê o que precisa para ajudar o aluno.</p>
          </div>
          <dl className="divide-y divide-line lg:col-span-8">
            {ROLES.map((r) => (
              <div key={r.role} className="grid gap-1 py-5 first:pt-0 sm:grid-cols-[180px_1fr] sm:gap-8">
                <dt className="font-display text-lg font-semibold text-ink">{r.role}</dt>
                <dd className="text-[1rem] leading-relaxed text-ink-muted">{r.does}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <section aria-labelledby="dados-titulo" className="mx-auto grid max-w-6xl gap-8 px-4 py-14 sm:px-6 lg:grid-cols-12 lg:py-20">
        <h2 id="dados-titulo" className="text-2xl font-semibold text-ink sm:text-[2rem] sm:leading-tight lg:col-span-4">
          Autorização e dados do aluno
        </h2>
        <div className="space-y-4 text-[1.0625rem] leading-relaxed text-ink-muted lg:col-span-7 lg:col-start-6">
          <p>
            Nenhum estudo é registrado antes da autorização do responsável. Se ela for retirada, o Marco para de usar os
            dados, desfaz o vínculo com o WhatsApp e tira o aluno das turmas.
          </p>
          <p>
            Do WhatsApp guardamos só o que a atividade precisa: o identificador da mensagem, o comando e o resultado. O
            texto das mensagens não fica salvo.
          </p>
          <p className="flex flex-wrap gap-x-6 gap-y-2 pt-2 text-[0.9375rem] font-semibold">
            <Link to="/faq" className="text-primary-ink underline decoration-accent/60 decoration-2 underline-offset-4 hover:decoration-accent">
              Ler as perguntas frequentes
            </Link>
            <Link to="/login" className="text-primary-ink underline decoration-accent/60 decoration-2 underline-offset-4 hover:decoration-accent">
              Entrar no Marco
            </Link>
          </p>
        </div>
      </section>
    </PublicLayout>
  );
}
