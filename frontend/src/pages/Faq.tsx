import { Link } from "react-router-dom";

import { PublicLayout } from "../components/PublicLayout";
import { FAQ } from "../data/faq";

/**
 * Monta a página a partir de src/data/faq.ts: editar perguntas não exige mexer aqui.
 * As respostas ficam abertas (leitura corrida e busca com Ctrl+F), com índice das seções ao lado.
 */
export default function Faq() {
  return (
    <PublicLayout>
      <div className="mx-auto grid max-w-6xl gap-10 px-4 pb-20 pt-12 sm:px-6 lg:grid-cols-12 lg:gap-12 lg:pt-20">
        <aside className="lg:sticky lg:top-8 lg:col-span-3 lg:self-start">
          <h1 className="m-rise text-balance text-4xl font-semibold leading-[1.05] text-ink sm:text-5xl">Perguntas frequentes</h1>
          <nav aria-label="Seções" className="mt-8 hidden lg:block">
            <ul className="space-y-0.5 border-l border-line text-sm">
              {FAQ.map((s) => (
                <li key={s.id}>
                  <a
                    href={`#${s.id}`}
                    className="-ml-px block border-l-2 border-transparent py-1.5 pl-4 text-ink-muted transition hover:border-accent hover:text-ink"
                  >
                    {s.title}
                  </a>
                </li>
              ))}
            </ul>
          </nav>
        </aside>

        <div className="space-y-16 lg:col-span-8 lg:col-start-5">
          {FAQ.map((section) => (
            <section key={section.id} id={section.id} aria-labelledby={`${section.id}-titulo`} className="scroll-mt-8">
              <h2 id={`${section.id}-titulo`} className="flex items-center gap-3 text-xl font-semibold text-ink">
                <span aria-hidden className="h-4 w-1 rounded-full bg-accent" />
                {section.title}
              </h2>
              <div className="mt-2 divide-y divide-line">
                {section.items.map((item) => (
                  <article key={item.id} id={item.id} className="scroll-mt-8 py-6">
                    <h3 className="text-[1.125rem] font-semibold leading-snug text-ink">
                      <a href={`#${item.id}`} className="hover:text-primary-ink">
                        {item.question}
                      </a>
                    </h3>
                    <div className="mt-2.5 max-w-2xl space-y-3 text-[1rem] leading-relaxed text-ink-muted">
                      {item.answer.map((p) => (
                        <p key={p}>{p}</p>
                      ))}
                      {item.list && (
                        <dl className="mt-1 divide-y divide-line rounded-2xl bg-surface px-4 shadow-card">
                          {item.list.map((t) => (
                            <div key={t.term} className="grid gap-x-6 gap-y-0.5 py-2.5 sm:grid-cols-[170px_1fr]">
                              <dt className="font-semibold text-ink">{t.term}</dt>
                              <dd>{t.text}</dd>
                            </div>
                          ))}
                        </dl>
                      )}
                    </div>
                  </article>
                ))}
              </div>
            </section>
          ))}
          <p className="text-[1rem] text-ink-muted">
            Ficou alguma dúvida sobre a proposta? Leia{" "}
            <Link to="/sobre" className="font-semibold text-primary-ink underline decoration-accent/60 decoration-2 underline-offset-4 hover:decoration-accent">
              Sobre nós
            </Link>
            .
          </p>
        </div>
      </div>
    </PublicLayout>
  );
}
