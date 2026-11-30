import { useState, type FormEvent } from "react";

import { api, ApiError } from "../../api";
import { StudentAvatar } from "../../components/Marco";
import { Badge, Button, ErrorBox, PageHeader, SelectField, Spinner, TextField } from "../../components/ui";
import { useApi } from "../../hooks";
import { checkBirthDate, checkEmail, checkName, checkNewPassword, FIELD_BY_CODE, formErrorMessage, gradeOptions, todayIso } from "../../lib/forms";
import type { StudentSummary } from "../../types";

type Field = "name" | "birth_date" | "email" | "grade" | "guardian_email" | "password";
const EMPTY = { name: "", birth_date: "", email: "", grade: "", guardian_email: "", password: "" };

function validate(v: typeof EMPTY): Partial<Record<Field, string>> {
  const errors: Partial<Record<Field, string>> = {};
  const set = (k: Field, m: string | null) => m && (errors[k] = m);
  set("name", checkName(v.name));
  set("birth_date", checkBirthDate(v.birth_date, false));
  set("email", checkEmail(v.email, "Informe o e-mail de acesso do aluno."));
  if (!v.grade) errors.grade = "Escolha o ano escolar.";
  set("guardian_email", checkEmail(v.guardian_email, "Informe o e-mail do responsável."));
  set("password", checkNewPassword(v.password));
  return errors;
}

export function TeacherStudents() {
  const waiting = useApi<StudentSummary[]>("/api/professor/alunos");
  const [values, setValues] = useState(EMPTY);
  const [submitted, setSubmitted] = useState(false);
  const [serverErrors, setServerErrors] = useState<Partial<Record<Field, string>>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [created, setCreated] = useState<StudentSummary | null>(null);

  const errors = validate(values);
  const errorFor = (f: Field) => serverErrors[f] ?? (submitted ? errors[f] : undefined) ?? null;
  const update = (f: Field) => (v: string) => {
    setValues((s) => ({ ...s, [f]: v }));
    setServerErrors((e) => ({ ...e, [f]: undefined }));
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (busy) return;
    setSubmitted(true);
    setCreated(null);
    if (Object.keys(errors).length) return;
    setBusy(true);
    setFormError(null);
    try {
      const student = await api<StudentSummary>("/api/professor/alunos", {
        method: "POST",
        body: { ...values, grade: Number(values.grade) },
      });
      setCreated(student);
      setValues(EMPTY);
      setSubmitted(false);
      waiting.reload();
    } catch (err) {
      const field = err instanceof ApiError ? (FIELD_BY_CODE[err.code] as Field | undefined) : undefined;
      if (field && err instanceof ApiError) setServerErrors({ [field]: err.message });
      else setFormError(formErrorMessage(err, "Não foi possível cadastrar o aluno."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Alunos"
        description="Cadastre o aluno com o e-mail do responsável. A equipe da escola coloca o aluno na turma."
      />

      <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr]">
        <form noValidate onSubmit={submit} className="space-y-4 rounded-2xl border border-line bg-surface p-5 shadow-card">
          <h2 className="text-lg font-semibold text-ink">Cadastrar aluno</h2>
          <div className="grid gap-4 sm:grid-cols-[1.4fr_1fr]">
            <TextField id="al-nome" label="Nome completo" value={values.name} onChange={update("name")} error={errorFor("name")} autoComplete="off" />
            <TextField
              id="al-nascimento"
              label="Data de nascimento"
              type="date"
              value={values.birth_date}
              onChange={update("birth_date")}
              error={errorFor("birth_date")}
              max={todayIso()}
              required
              autoComplete="off"
            />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <TextField
              id="al-email"
              label="E-mail de acesso do aluno"
              type="email"
              inputMode="email"
              value={values.email}
              onChange={update("email")}
              error={errorFor("email")}
              autoComplete="off"
            />
            <SelectField
              id="al-ano"
              label="Ano escolar"
              value={values.grade}
              onChange={update("grade")}
              options={gradeOptions("Escolha o ano")}
              error={errorFor("grade")}
            />
          </div>
          <TextField
            id="al-resp"
            label="E-mail do responsável"
            type="email"
            inputMode="email"
            value={values.guardian_email}
            onChange={update("guardian_email")}
            error={errorFor("guardian_email")}
            hint="O responsável precisa ter conta no Marco. Ele autoriza o uso no painel dele."
            autoComplete="off"
          />
          <TextField
            id="al-senha"
            label="Senha inicial"
            type="text"
            value={values.password}
            onChange={update("password")}
            error={errorFor("password")}
            hint="Mínimo de 8 caracteres, com letras e números. Entregue ao aluno."
            autoComplete="new-password"
          />
          {formError && <ErrorBox message={formError} />}
          {created && (
            <p role="status" className="rounded-xl border border-green-200 bg-green-50 px-3.5 py-3 text-sm text-green-900">
              {created.name} foi cadastrado e está vinculado a {created.guardian_name}.
            </p>
          )}
          <Button type="submit" loading={busy} className="w-full sm:w-auto">
            {busy ? "Cadastrando…" : "Cadastrar aluno"}
          </Button>
        </form>

        <section aria-labelledby="aguardando-titulo">
          <h2 id="aguardando-titulo" className="text-lg font-semibold text-ink">
            Aguardando turma
          </h2>
          <p className="mt-1 text-sm text-ink-muted">Alunos da escola que ainda não estão em nenhuma turma.</p>
          {waiting.loading && <Spinner />}
          {waiting.error && <ErrorBox message="Não foi possível carregar a lista." />}
          {waiting.data && waiting.data.length === 0 && (
            <p className="mt-4 rounded-xl border border-dashed border-line px-4 py-6 text-center text-sm text-ink-muted">
              Todos os alunos da escola já estão em turmas.
            </p>
          )}
          {waiting.data && waiting.data.length > 0 && (
            <ul className="mt-4 divide-y divide-line rounded-2xl border border-line bg-surface">
              {waiting.data.map((s) => (
                <li key={s.id} className="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
                  <StudentAvatar value={s.avatar} size={36} />
                  <div className="min-w-0 flex-1">
                    <div className="truncate font-medium text-ink">{s.name}</div>
                    <div className="truncate text-xs text-ink-muted">
                      {s.grade}º ano · responsável: {s.guardian_name}
                    </div>
                  </div>
                  {s.consent ? <Badge tone="primary">Autorizado</Badge> : <Badge tone="accent">Aguardando autorização</Badge>}
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
