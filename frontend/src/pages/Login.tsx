import { useEffect, useState, type CSSProperties, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate, useSearchParams } from "react-router-dom";

import { ApiError } from "../api";
import { homeAfterLogin, useAuth } from "../auth";
import { WhatsAppScene } from "../components/demos";
import { PublicLayout } from "../components/PublicLayout";
import { Button, ErrorBox, SelectField, TextField } from "../components/ui";
import { useApi } from "../hooks";
import { checkBirthDate, checkEmail, checkName, checkNewPassword, FIELD_BY_CODE, formErrorMessage, gradeOptions, todayIso } from "../lib/forms";
import type { DemoAccount, Role } from "../types";

type Mode = "entrar" | "cadastro";

/** Atraso da entrada em sequência (index.css, .m-rise). */
const delay = (ms: number) => ({ "--d": `${ms}ms` }) as CSSProperties;
type Field = "name" | "birth_date" | "email" | "password" | "grade" | "guardian_email";
type Values = Record<Field, string>;
type Errors = Partial<Record<Field, string>>;

/** Os quatro cargos da tela de acesso. "Equipe" é a equipe da escola (gestão). */
const ROLES: { id: Role; label: string; about: string; signup: boolean }[] = [
  {
    id: "aluno",
    label: "Aluno",
    about: "Estude pelo app ou pelo WhatsApp. Para criar a conta, tenha em mãos o e-mail do seu responsável.",
    signup: true,
  },
  {
    id: "professor",
    label: "Professor",
    about: "Acompanhe as turmas, cadastre alunos e revise conteúdos. A conta de professor é criada pela equipe da escola.",
    signup: false,
  },
  {
    id: "responsavel",
    label: "Responsável",
    about: "Autorize o uso, vincule o WhatsApp do seu filho e acompanhe o progresso dele.",
    signup: true,
  },
  {
    id: "admin_escola",
    label: "Equipe",
    about: "Monte as turmas e organize alunos e professores. O acesso da equipe é liberado quando a escola passa a usar o Marco.",
    signup: false,
  },
];

const EMPTY: Values = { name: "", birth_date: "", email: "", password: "", grade: "", guardian_email: "" };

function roleFrom(value: string | null): Role {
  return ROLES.some((r) => r.id === value) ? (value as Role) : "aluno";
}

function validate(mode: Mode, role: Role, v: Values): Errors {
  const errors: Errors = {};
  const set = (field: Field, message: string | null) => {
    if (message) errors[field] = message;
  };
  if (mode === "entrar") {
    set("email", checkEmail(v.email, "Informe seu e-mail."));
    if (!v.password) errors.password = "Informe sua senha.";
    return errors;
  }
  set("name", checkName(v.name));
  set(
    "birth_date",
    checkBirthDate(v.birth_date, role !== "aluno", "É preciso ter 18 anos ou mais para ser responsável. Se você é estudante, escolha Aluno."),
  );
  set("email", checkEmail(v.email, "Informe seu e-mail."));
  if (role === "aluno") {
    if (!v.grade) errors.grade = "Escolha o seu ano.";
    set("guardian_email", checkEmail(v.guardian_email, "Informe o e-mail do seu responsável."));
  }
  set("password", checkNewPassword(v.password));
  return errors;
}

function initials(name: string): string {
  const parts = name.trim().split(/\s+/);
  return ((parts[0]?.[0] ?? "") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}

export default function Login({ mode: routeMode }: { mode: Mode }) {
  const { me, login, signup, quickLogin } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [params, setParams] = useSearchParams();
  const from = (location.state as { from?: string } | null)?.from ?? null;
  const demo = useApi<DemoAccount[]>("/api/auth/contas-demo");

  const role = roleFrom(params.get("cargo"));
  const roleInfo = ROLES.find((r) => r.id === role)!;
  const mode: Mode = roleInfo.signup ? routeMode : "entrar";

  const [values, setValues] = useState<Values>(EMPTY);
  const [submitted, setSubmitted] = useState(false);
  const [serverErrors, setServerErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<{ text: string; switchTo?: Role } | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState<null | "form" | string>(null); // "form" ou o e-mail da conta demo

  // Trocar de cargo ou de aba mantém o e-mail, mas zera senha e erros.
  useEffect(() => {
    setSubmitted(false);
    setServerErrors({});
    setFormError(null);
    setValues((v) => ({ ...v, password: "" }));
  }, [mode, role]);

  if (me) return <Navigate to={homeAfterLogin(me.user.role, from)} replace />;

  const errors = validate(mode, role, values);
  const errorFor = (f: Field) => serverErrors[f] ?? (submitted ? errors[f] : undefined) ?? null;
  const update = (f: Field) => (v: string) => {
    setValues((s) => ({ ...s, [f]: v }));
    setServerErrors((e) => ({ ...e, [f]: undefined }));
    setFormError(null);
  };

  const selectRole = (next: Role) => {
    const p = new URLSearchParams(params);
    p.set("cargo", next);
    setParams(p, { replace: true, state: location.state });
  };
  const hrefFor = (target: Mode) => `${target === "entrar" ? "/login" : "/cadastro"}?cargo=${role}`;

  const fail = (err: unknown) => {
    if (err instanceof ApiError) {
      if (err.code === "credenciais_invalidas") return setFormError({ text: "E-mail ou senha incorretos. Confira e tente de novo." });
      if (err.code === "cargo_diferente") {
        const right = ROLES.find((r) => err.message.includes(`de ${r.label}`));
        return setFormError({ text: err.message, switchTo: right?.id });
      }
      const field = FIELD_BY_CODE[err.code] as Field | undefined;
      if (field) {
        const text = err.code === "email_em_uso" ? "Já existe uma conta com este e-mail." : err.message;
        return setServerErrors({ [field]: text });
      }
    }
    setFormError({ text: formErrorMessage(err, mode === "cadastro" ? "Não foi possível criar a conta." : "Não foi possível entrar.") });
  };

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (busy) return;
    setSubmitted(true);
    const first = Object.keys(errors)[0];
    if (first) {
      document.getElementById(`acesso-${first}`)?.focus();
      return;
    }
    setBusy("form");
    setFormError(null);
    setServerErrors({});
    try {
      const data =
        mode === "cadastro"
          ? await signup({
              role: role as "aluno" | "responsavel",
              name: values.name,
              email: values.email,
              password: values.password,
              birth_date: values.birth_date,
              ...(role === "aluno" ? { grade: Number(values.grade), guardian_email: values.guardian_email } : {}),
            })
          : await login(values.email, values.password, role);
      navigate(homeAfterLogin(data.user.role, from), { replace: true });
    } catch (err) {
      fail(err);
      setBusy(null);
    }
  };

  const quickLogin_ = async (account: DemoAccount) => {
    if (busy) return;
    setBusy(account.email);
    setFormError(null);
    try {
      const data = await quickLogin(account.email);
      navigate(homeAfterLogin(data.user.role, from), { replace: true });
    } catch (err) {
      setFormError({ text: formErrorMessage(err, "Não foi possível entrar com esta conta.") });
      setBusy(null);
    }
  };

  return (
    <PublicLayout>
      <div className="mx-auto grid max-w-6xl gap-x-12 gap-y-10 px-4 pb-20 pt-10 sm:px-6 lg:grid-cols-12 lg:pt-16">
        <div className="lg:col-span-6 xl:col-span-7">
          <h1 className="m-rise text-balance font-display text-[2.4rem] font-semibold leading-[1.05] tracking-tight text-ink sm:text-[3.4rem]">
            Aprenda no seu ritmo, <span className="text-primary-ink">um</span>{" "}
            <span className="relative inline-block whitespace-nowrap text-primary-ink">
              marco
              <svg
                aria-hidden
                viewBox="0 0 200 14"
                preserveAspectRatio="none"
                className="absolute -bottom-1.5 left-0 h-3 w-full text-accent"
              >
                <path
                  className="m-draw"
                  pathLength={1}
                  d="M3 9.5C45 4.5 120 3 197 6.5"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="5"
                  strokeLinecap="round"
                />
              </svg>
            </span>{" "}
            <span className="text-primary-ink">de cada vez.</span>
          </h1>
          <p className="m-rise mt-6 max-w-lg text-lg leading-relaxed text-ink-muted" style={delay(90)}>
            Matemática e Língua Portuguesa do 1º ao 9º ano, com estudo pelo aplicativo ou pelo WhatsApp e acompanhamento da família e da escola.
          </p>
          <div className="m-rise mt-12 hidden max-w-md lg:block" style={delay(220)}>
            <WhatsAppScene animated />
          </div>
        </div>

        <section aria-labelledby="acesso-titulo" style={delay(150)} className="m-rise self-start rounded-[1.75rem] bg-surface p-5 shadow-lift ring-1 ring-line/60 sm:p-7 lg:col-span-6 xl:col-span-5">
          <h2 id="acesso-titulo" className="sr-only">
            Acesso
          </h2>
          <fieldset>
            <legend className="text-sm font-medium text-ink">Entrar como</legend>
            <div className="mt-2 grid grid-cols-2 gap-1 rounded-xl bg-raised p-1 sm:grid-cols-4">
              {ROLES.map((r) => (
                <label
                  key={r.id}
                  className={`relative cursor-pointer rounded-lg px-2 py-2.5 text-center text-sm font-semibold transition has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-primary ${
                    role === r.id
                      ? "m-indicator bg-surface text-ink shadow-card after:absolute after:inset-x-5 after:bottom-1 after:h-0.5 after:rounded-full after:bg-accent"
                      : "text-ink-muted hover:text-ink"
                  }`}
                >
                  <input
                    type="radio"
                    name="cargo"
                    value={r.id}
                    checked={role === r.id}
                    onChange={() => selectRole(r.id)}
                    className="sr-only"
                  />
                  {r.label}
                </label>
              ))}
            </div>
            <p className="mt-3 min-h-[2.75rem] text-sm leading-relaxed text-ink-muted">{roleInfo.about}</p>
          </fieldset>

          {roleInfo.signup && (
            <nav aria-label="Entrar ou criar conta" className="mt-4 flex gap-6 border-b border-line text-sm font-semibold">
              {(["entrar", "cadastro"] as const).map((m) => (
                <Link
                  key={m}
                  to={hrefFor(m)}
                  state={location.state}
                  replace
                  aria-current={mode === m ? "page" : undefined}
                  className={`-mb-px border-b-2 pb-2.5 transition ${
                    mode === m ? "border-accent text-ink" : "border-transparent text-ink-muted hover:text-ink"
                  }`}
                >
                  {m === "entrar" ? "Entrar" : "Criar conta"}
                </Link>
              ))}
            </nav>
          )}

          {mode === "entrar" && (
            <QuickAccess accounts={(demo.data ?? []).filter((a) => a.role === role)} busy={busy} onPick={quickLogin_} />
          )}
          <form key={`${mode}-${role}`} className="mt-5 space-y-4" noValidate onSubmit={onSubmit}>
            {mode === "cadastro" && (
              <>
                <TextField id="acesso-name" label="Nome completo" value={values.name} onChange={update("name")} error={errorFor("name")} autoComplete="name" />
                <TextField
                  id="acesso-birth_date"
                  label="Data de nascimento"
                  type="date"
                  value={values.birth_date}
                  onChange={update("birth_date")}
                  error={errorFor("birth_date")}
                  max={todayIso()}
                  required
                  autoComplete="bday"
                  hint={role === "aluno" ? "Não dá para mudar depois do cadastro." : "Conta de responsável: 18 anos ou mais. Não dá para mudar depois."}
                />
              </>
            )}
            <TextField
              id="acesso-email"
              label="E-mail"
              type="email"
              inputMode="email"
              value={values.email}
              onChange={update("email")}
              error={errorFor("email")}
              autoComplete={mode === "cadastro" ? "email" : "username"}
            />
            {serverErrors.email && mode === "cadastro" && (
              <p className="-mt-2 text-sm">
                <Link to={hrefFor("entrar")} state={location.state} replace className="font-semibold text-primary-ink hover:underline">
                  Entrar com este e-mail
                </Link>
              </p>
            )}
            {mode === "cadastro" && role === "aluno" && (
              <>
                <SelectField
                  id="acesso-grade"
                  label="Seu ano escolar"
                  value={values.grade}
                  onChange={update("grade")}
                  options={gradeOptions("Escolha o ano")}
                  error={errorFor("grade")}
                />
                <TextField
                  id="acesso-guardian_email"
                  label="E-mail do seu responsável"
                  type="email"
                  inputMode="email"
                  value={values.guardian_email}
                  onChange={update("guardian_email")}
                  error={errorFor("guardian_email")}
                  hint="Ele precisa ter conta no Marco. Você começa a estudar quando ele autorizar."
                  autoComplete="off"
                />
              </>
            )}
            <TextField
              id="acesso-password"
              label="Senha"
              type={showPassword ? "text" : "password"}
              value={values.password}
              onChange={update("password")}
              error={errorFor("password")}
              hint={mode === "cadastro" ? "Mínimo de 8 caracteres, com letras e números." : undefined}
              autoComplete={mode === "cadastro" ? "new-password" : "current-password"}
              trailing={
                <button
                  type="button"
                  onClick={() => setShowPassword((s) => !s)}
                  aria-pressed={showPassword}
                  aria-controls="acesso-password"
                  className="rounded-lg px-2.5 py-1.5 text-xs font-semibold text-primary-ink hover:bg-primary-soft"
                >
                  {showPassword ? "Ocultar" : "Mostrar"}
                </button>
              }
            />

            {formError && (
              <div className="space-y-2">
                <ErrorBox message={formError.text} />
                {formError.switchTo && (
                  <button
                    type="button"
                    onClick={() => selectRole(formError.switchTo!)}
                    className="text-sm font-semibold text-primary-ink hover:underline"
                  >
                    Entrar como {ROLES.find((r) => r.id === formError.switchTo)!.label}
                  </button>
                )}
              </div>
            )}

            <Button type="submit" loading={busy === "form"} disabled={Boolean(busy)} className="w-full py-3 text-[0.9375rem]">
              {busy === "form"
                ? mode === "cadastro"
                  ? "Criando a conta…"
                  : "Entrando…"
                : mode === "cadastro"
                  ? `Criar conta de ${roleInfo.label.toLowerCase()}`
                  : `Entrar como ${roleInfo.label.toLowerCase()}`}
            </Button>
          </form>
        </section>
      </div>
    </PublicLayout>
  );
}

/* ---------- Acesso rápido (contas salvas do ambiente de testes) ---------- */

const AVATAR: Record<Role, string> = {
  aluno: "bg-accent-soft text-accent-ink",
  responsavel: "bg-green-50 text-green-800",
  professor: "bg-primary-soft text-primary-strong",
  admin_escola: "bg-raised text-ink",
};

/**
 * Lista compacta de contas do cargo escolhido, no estilo "escolha uma conta". Um toque entra;
 * nenhuma senha passa pela tela nem pelo navegador (POST /api/auth/acesso-rapido).
 * Some quando o backend desliga o acesso rápido (lista vazia).
 */
function QuickAccess({ accounts, busy, onPick }: { accounts: DemoAccount[]; busy: string | null; onPick: (a: DemoAccount) => void }) {
  if (!accounts.length) return null;
  return (
    <div className="mt-5">
      <h3 className="text-xs font-semibold text-ink-muted">Acesso rápido</h3>
      <ul className="m-stagger -mx-2 mt-1.5">
        {accounts.map((a) => (
          <li key={a.email}>
            <AccountRow account={a} busy={busy} onPick={onPick} />
          </li>
        ))}
      </ul>
      <div className="mt-4 flex items-center gap-3 text-xs text-ink-muted" aria-hidden>
        <span className="h-px flex-1 bg-line" />
        ou com e-mail e senha
        <span className="h-px flex-1 bg-line" />
      </div>
    </div>
  );
}

function AccountRow({ account, busy, onPick }: { account: DemoAccount; busy: string | null; onPick: (a: DemoAccount) => void }) {
  const loading = busy === account.email;
  const tags = account.tags ?? [];
  const attention = tags.find((t) => t.tone === "accent");
  const context = tags.filter((t) => t !== attention).slice(0, 2).map((t) => t.label).join(" · ");
  return (
    <button
      type="button"
      onClick={() => onPick(account)}
      disabled={Boolean(busy)}
      aria-busy={loading || undefined}
      aria-label={`Entrar como ${account.name}`}
      className="m-press group flex w-full items-center gap-3 rounded-xl px-2 py-2 text-left transition hover:bg-raised focus-visible:bg-raised focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary disabled:cursor-wait disabled:opacity-60"
    >
      <span aria-hidden className={`grid h-9 w-9 shrink-0 place-items-center rounded-full text-[0.8125rem] font-bold ${AVATAR[account.role]}`}>
        {initials(account.name)}
      </span>
      <span className="min-w-0 flex-1">
        <span className="block truncate text-[0.9375rem] font-medium text-ink">{account.name}</span>
        <span className="block truncate text-[0.8125rem] text-ink-muted">
          {context}
          {attention && (
            <>
              {context && " · "}
              <span className="font-medium text-accent-ink">{attention.label}</span>
            </>
          )}
        </span>
      </span>
      {loading ? (
        <span aria-hidden className="h-4 w-4 animate-spin rounded-full border-2 border-primary/30 border-t-primary" />
      ) : (
        <span aria-hidden className="text-sm font-semibold text-primary-ink opacity-0 transition group-hover:opacity-100 group-focus-visible:opacity-100">
          Entrar
        </span>
      )}
    </button>
  );
}
