import type { ReactNode } from "react";

import { useAuth } from "../auth";
import { Button, PageHeader } from "../components/ui";
import { formatBirthDate } from "../lib/forms";
import { usePreferences, type FontScale } from "../preferences";
import { useTheme } from "../theme";

const ROLE_LABEL: Record<string, string> = {
  aluno: "Aluno",
  responsavel: "Responsável",
  professor: "Professor",
  admin_escola: "Equipe da escola",
};

/** Quem corrige os dados da conta, por cargo: a tela só mostra os dados. */
const FIXED = "Nome, e-mail e data de nascimento não podem ser alterados por aqui.";
const WHO_FIXES: Record<string, string> = {
  aluno: `${FIXED} Para corrigir, fale com seu responsável ou com a escola.`,
  responsavel: FIXED,
  professor: `${FIXED} Para corrigir, fale com a equipe da escola.`,
  admin_escola: FIXED,
};

function Section({ id, title, description, children }: { id: string; title: string; description?: string; children: ReactNode }) {
  return (
    <section aria-labelledby={id} className="grid gap-4 border-t border-line/70 py-8 first:border-t-0 first:pt-2 md:grid-cols-[220px_1fr] md:gap-10">
      <div>
        <h2 id={id} className="text-lg font-semibold text-ink">
          {title}
        </h2>
        {description && <p className="mt-1 text-sm text-ink-muted">{description}</p>}
      </div>
      <div className="space-y-5">{children}</div>
    </section>
  );
}

function ReadOnlyField({ id, label, value }: { id: string; label: string; value: string }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 flex items-center gap-1.5 text-sm font-medium text-ink">
        {label}
        <svg aria-hidden viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" className="text-ink-muted">
          <rect x="5" y="11" width="14" height="9" rx="2" />
          <path d="M8 11V8a4 4 0 0 1 8 0v3" />
        </svg>
        <span className="sr-only">(não editável)</span>
      </label>
      <input
        id={id}
        value={value}
        readOnly
        aria-readonly="true"
        tabIndex={0}
        className="block w-full cursor-default rounded-xl border border-line/70 bg-raised px-3.5 py-2.5 text-[0.9375rem] text-ink-muted focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
      />
    </div>
  );
}

/** Grupo de opções exclusivas (rádio) com visual segmentado. */
function Segmented<T extends string>({
  name,
  legend,
  value,
  options,
  onChange,
  hint,
}: {
  name: string;
  legend: string;
  value: T;
  options: { value: T; label: string; sample?: string }[];
  onChange: (v: T) => void;
  hint?: string;
}) {
  return (
    <fieldset>
      <legend className="text-sm font-medium text-ink">{legend}</legend>
      <div className="mt-2 grid gap-1 rounded-xl bg-raised p-1" style={{ gridTemplateColumns: `repeat(${options.length}, minmax(0, 1fr))` }}>
        {options.map((o) => (
          <label
            key={o.value}
            className={`relative cursor-pointer rounded-lg px-2 py-2.5 text-center text-sm font-semibold transition-colors duration-150 has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-primary ${
              value === o.value
                ? "m-indicator bg-surface text-ink shadow-card after:absolute after:inset-x-5 after:bottom-1 after:h-0.5 after:rounded-full after:bg-accent"
                : "text-ink-muted hover:text-ink"
            }`}
          >
            <input type="radio" name={name} value={o.value} checked={value === o.value} onChange={() => onChange(o.value)} className="sr-only" />
            {o.sample && (
              <span aria-hidden className="block font-display leading-none" style={{ fontSize: o.sample }}>
                Aa
              </span>
            )}
            <span className={o.sample ? "mt-1 block text-xs font-medium" : ""}>{o.label}</span>
          </label>
        ))}
      </div>
      {hint && <p className="mt-2 text-xs text-ink-muted">{hint}</p>}
    </fieldset>
  );
}

/** Interruptor acessível (role="switch"), com título e explicação. */
function Toggle({ id, label, description, checked, onChange, disabled }: { id: string; label: string; description: string; checked: boolean; onChange: (v: boolean) => void; disabled?: boolean }) {
  return (
    <div className="flex items-start justify-between gap-6">
      <div>
        <div id={`${id}-rotulo`} className="text-sm font-medium text-ink">
          {label}
        </div>
        <p id={`${id}-desc`} className="mt-0.5 text-sm text-ink-muted">
          {description}
        </p>
      </div>
      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        aria-labelledby={`${id}-rotulo`}
        aria-describedby={`${id}-desc`}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className={`relative mt-0.5 h-7 w-12 shrink-0 rounded-full transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-surface disabled:cursor-not-allowed disabled:opacity-60 ${
          checked ? "bg-primary" : "bg-slate-300"
        }`}
      >
        <span
          aria-hidden
          className={`absolute left-1 top-1 h-5 w-5 rounded-full bg-white shadow transition-transform duration-200 ${checked ? "translate-x-5" : ""}`}
        />
      </button>
    </div>
  );
}

export default function Settings() {
  const { me } = useAuth();
  const { prefs, update, reset, systemReducesMotion } = usePreferences();
  const { choice, setChoice } = useTheme();
  if (!me) return null;

  const isDefault =
    choice === "system" && prefs.fontScale === "normal" && !prefs.readingSpacing && !prefs.highContrast && !prefs.reduceMotion;

  return (
    <div className="space-y-6">
      <PageHeader title="Configurações" description="As preferências de leitura valem para este aparelho e são aplicadas na hora." />

      <div className="rounded-3xl border border-line/70 bg-surface px-5 shadow-card sm:px-8">
        <Section id="conta" title="Conta" description={WHO_FIXES[me.user.role]}>
          <div className="grid gap-4 sm:grid-cols-2">
            <ReadOnlyField id="cfg-nome" label="Nome" value={me.user.name} />
            <ReadOnlyField id="cfg-email" label="E-mail" value={me.user.email} />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <ReadOnlyField id="cfg-nascimento" label="Data de nascimento" value={formatBirthDate(me.user.birth_date)} />
            <ReadOnlyField id="cfg-cargo" label="Cargo" value={ROLE_LABEL[me.user.role] ?? me.user.role} />
          </div>
        </Section>

        <Section id="aparencia" title="Aparência" description="O botão de tema no topo da tela usa a mesma escolha.">
          <Segmented
            name="tema"
            legend="Tema"
            value={choice}
            onChange={setChoice}
            options={[
              { value: "light", label: "Claro" },
              { value: "dark", label: "Escuro" },
              { value: "system", label: "Do sistema" },
            ]}
          />
        </Section>

        <Section id="leitura" title="Leitura" description="Tamanho, espaçamento e contraste do texto.">
          <Segmented<FontScale>
            name="tamanho"
            legend="Tamanho do texto"
            value={prefs.fontScale}
            onChange={(fontScale) => update({ fontScale })}
            options={[
              { value: "normal", label: "Normal", sample: "1rem" },
              { value: "grande", label: "Grande", sample: "1.2rem" },
              { value: "maior", label: "Maior", sample: "1.4rem" },
            ]}
          />
          <Toggle
            id="cfg-espaco"
            label="Leitura facilitada"
            description="Mais espaço entre letras, palavras e linhas."
            checked={prefs.readingSpacing}
            onChange={(readingSpacing) => update({ readingSpacing })}
          />
          <Toggle
            id="cfg-contraste"
            label="Alto contraste"
            description="Textos secundários mais fortes, bordas visíveis e links sublinhados."
            checked={prefs.highContrast}
            onChange={(highContrast) => update({ highContrast })}
          />
        </Section>

        <Section id="movimento" title="Movimento">
          <Toggle
            id="cfg-movimento"
            label="Reduzir animações"
            description={
              systemReducesMotion
                ? "Seu sistema já pede menos movimento, então as animações do Marco estão desligadas."
                : "Desliga transições de tela, barras que avançam e efeitos de passar o mouse. Os jogos continuam funcionando."
            }
            checked={prefs.reduceMotion || systemReducesMotion}
            disabled={systemReducesMotion}
            onChange={(reduceMotion) => update({ reduceMotion })}
          />
        </Section>
      </div>

      <div className="flex justify-end">
        <Button
          variant="secondary"
          disabled={isDefault}
          onClick={() => {
            reset();
            setChoice("system");
          }}
        >
          Restaurar padrões
        </Button>
      </div>
    </div>
  );
}
