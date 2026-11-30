import { useMemo, useState, type FormEvent } from "react";

import { api, ApiError } from "../../api";
import { IconPlus, IconX } from "../../components/icons";
import { AvatarStack, StudentAvatar } from "../../components/Marco";
import { Badge, Button, ErrorBox, PageHeader, SelectField, Spinner, TabPanel, Tabs, TextField } from "../../components/ui";
import { useApi } from "../../hooks";
import { checkBirthDate, checkEmail, checkName, checkNewPassword, FIELD_BY_CODE, formErrorMessage, GRADES, todayIso } from "../../lib/forms";
import type { SchoolClassInfo, SchoolStudent, User } from "../../types";
import { EngagementPanel } from "../professor/Review";

type TabId = "turmas" | "alunos" | "professores" | "acompanhamento";

/** Mensagens das regras de alocação (backend: consentimento e teto técnico de 150 por turma). */
function allocationError(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.code === "consentimento_necessario") return "O responsável ainda não autorizou este aluno. A turma só recebe alunos autorizados.";
    if (e.status === 404) return "Não encontramos um aluno com esse e-mail.";
    if (e.status === 409) return e.message.charAt(0).toUpperCase() + e.message.slice(1);
  }
  return formErrorMessage(e, "Não foi possível incluir o aluno.");
}

export function AdminHome() {
  const classes = useApi<SchoolClassInfo[]>("/api/admin/turmas");
  const students = useApi<SchoolStudent[]>("/api/admin/alunos");
  const teachers = useApi<User[]>("/api/admin/professores");
  const [tab, setTab] = useState<TabId>("turmas");

  const unassigned = students.data?.filter((s) => s.classes.length === 0) ?? [];
  const pendingConsent = students.data?.filter((s) => !s.consent) ?? [];

  const refresh = () => {
    classes.reload();
    students.reload();
  };

  const tabs = [
    { id: "turmas", label: "Turmas", count: classes.data?.length },
    { id: "alunos", label: "Alunos", count: students.data?.length },
    { id: "professores", label: "Professores", count: teachers.data?.length },
    { id: "acompanhamento", label: "Acompanhamento" },
  ] as const;

  return (
    <div className="space-y-6">
      <PageHeader title="Gestão da escola" description="Turmas, alunos e professores. A escola monta cada turma; não há código de entrada." />

      {(unassigned.length > 0 || pendingConsent.length > 0) && (
        <ul className="flex flex-wrap gap-2 text-sm" aria-label="Pendências">
          {unassigned.length > 0 && (
            <li>
              <button
                type="button"
                onClick={() => setTab("alunos")}
                className="rounded-full border border-accent/30 bg-accent-soft px-3 py-1.5 font-medium text-accent-ink transition hover:border-accent/60"
              >
                {unassigned.length} {unassigned.length === 1 ? "aluno sem turma" : "alunos sem turma"}
              </button>
            </li>
          )}
          {pendingConsent.length > 0 && (
            <li className="rounded-full border border-line px-3 py-1.5 text-ink-muted">
              {pendingConsent.length} aguardando autorização do responsável
            </li>
          )}
        </ul>
      )}

      <Tabs label="Gestão da escola" tabs={tabs} value={tab} onChange={setTab} />

      <TabPanel id={tab}>
      {tab === "turmas" &&
        (classes.loading ? (
          <Spinner />
        ) : classes.error || !classes.data ? (
          <ErrorBox message="Não foi possível carregar as turmas." />
        ) : (
          <ClassesTab
            classes={classes.data}
            teachers={teachers.data ?? []}
            unassigned={unassigned}
            onChanged={(c) => {
              classes.setData(classes.data!.some((x) => x.id === c.id) ? classes.data!.map((x) => (x.id === c.id ? c : x)) : [...classes.data!, c]);
              students.reload();
            }}
          />
        ))}
      {tab === "alunos" &&
        (students.loading ? (
          <Spinner />
        ) : students.error || !students.data ? (
          <ErrorBox message="Não foi possível carregar os alunos." />
        ) : (
          <StudentsTab students={students.data} classes={classes.data ?? []} onChanged={refresh} />
        ))}
      {tab === "professores" && (
        <TeachersTab teachers={teachers.data ?? []} classes={classes.data ?? []} onCreated={(t) => teachers.setData([...(teachers.data ?? []), t])} />
      )}
      {tab === "acompanhamento" && <EngagementPanel />}
      </TabPanel>
    </div>
  );
}

/* ---------- Turmas ---------- */

function ClassesTab({
  classes,
  teachers,
  unassigned,
  onChanged,
}: {
  classes: SchoolClassInfo[];
  teachers: User[];
  unassigned: SchoolStudent[];
  onChanged: (c: SchoolClassInfo) => void;
}) {
  const [open, setOpen] = useState<string | null>(classes[0]?.id ?? null);
  return (
    <div className="space-y-6">
      <ul className="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">
        {classes.map((c) => (
          <ClassRow
            key={c.id}
            cls={c}
            teachers={teachers}
            unassigned={unassigned}
            expanded={open === c.id}
            onToggle={() => setOpen(open === c.id ? null : c.id)}
            onChanged={onChanged}
          />
        ))}
        {classes.length === 0 && <li className="px-4 py-6 text-center text-sm text-ink-muted">Nenhuma turma criada ainda.</li>}
      </ul>
      <NewClassForm teachers={teachers} onCreated={onChanged} />
    </div>
  );
}

function ClassRow({
  cls,
  teachers,
  unassigned,
  expanded,
  onToggle,
  onChanged,
}: {
  cls: SchoolClassInfo;
  teachers: User[];
  unassigned: SchoolStudent[];
  expanded: boolean;
  onToggle: () => void;
  onChanged: (c: SchoolClassInfo) => void;
}) {
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // Sem limite pedagógico de alunos; max_size (150) é só o teto técnico da lista.
  const full = cls.members.length >= cls.max_size;
  const candidates = unassigned.filter((s) => s.consent);

  const add = async (studentEmail: string) => {
    setBusy(true);
    setError(null);
    try {
      onChanged(await api<SchoolClassInfo>(`/api/admin/turmas/${cls.id}/alunos`, { method: "POST", body: { student_email: studentEmail } }));
      setEmail("");
    } catch (e) {
      setError(allocationError(e));
    } finally {
      setBusy(false);
    }
  };
  const remove = async (sid: string) => {
    setError(null);
    try {
      onChanged(await api<SchoolClassInfo>(`/api/admin/turmas/${cls.id}/alunos/${sid}`, { method: "DELETE" }));
    } catch (e) {
      setError(formErrorMessage(e, "Não foi possível tirar o aluno da turma."));
    }
  };
  const setTeacher = async (teacherId: string) => {
    setError(null);
    try {
      onChanged(await api<SchoolClassInfo>(`/api/admin/turmas/${cls.id}`, { method: "PATCH", body: { teacher_id: teacherId || null } }));
    } catch (e) {
      setError(formErrorMessage(e, "Não foi possível trocar o professor."));
    }
  };

  return (
    <li>
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={expanded}
        className="grid w-full grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1 px-4 py-4 text-left transition hover:bg-raised sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto]"
      >
        <span className="min-w-0">
          <span className="block font-display text-lg font-semibold text-ink">{cls.name}</span>
          <span className="block text-xs text-ink-muted">{cls.grade}º ano</span>
        </span>
        <span className="hidden truncate text-sm text-ink-muted sm:block">{cls.teacher ? cls.teacher.name : "Sem professor"}</span>
        <span className="flex items-center justify-end gap-3">
          {cls.members.length > 0 && (
            <span className="hidden md:inline-flex">
              <AvatarStack people={cls.members} max={5} size={26} />
            </span>
          )}
          <span className="text-sm tabular-nums text-ink">
            {cls.members.length} {cls.members.length === 1 ? "aluno" : "alunos"}
          </span>
        </span>
      </button>

      {expanded && (
        <div className="space-y-5 border-t border-line bg-canvas/60 px-4 py-5">
          <div className="max-w-sm">
            <SelectField
              id={`prof-${cls.id}`}
              label="Professor da turma"
              value={cls.teacher?.id ?? ""}
              onChange={setTeacher}
              options={[{ value: "", label: "Sem professor" }, ...teachers.map((t) => ({ value: t.id, label: t.name }))]}
            />
          </div>

          <div>
            <h3 className="text-sm font-semibold text-ink">Alunos</h3>
            {cls.members.length === 0 ? (
              <p className="mt-1 text-sm text-ink-muted">Nenhum aluno nesta turma.</p>
            ) : (
              <ul className="mt-2 flex flex-wrap gap-1.5">
                {cls.members.map((m) => (
                  <li key={m.id} className="inline-flex items-center gap-1.5 rounded-full border border-line bg-surface py-0.5 pl-0.5 pr-1 text-sm text-ink">
                    <StudentAvatar value={m.avatar} size={24} />
                    {m.name}
                    <button
                      type="button"
                      onClick={() => remove(m.id)}
                      className="grid h-6 w-6 place-items-center rounded-full text-ink-muted transition hover:bg-red-50 hover:text-red-700"
                      aria-label={`Tirar ${m.name} da turma`}
                    >
                      <IconX size={14} />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {!full && (
            <div className="grid gap-4 lg:grid-cols-2">
              {candidates.length > 0 && (
                <div>
                  <h3 className="text-sm font-semibold text-ink">Sem turma e autorizados</h3>
                  <ul className="mt-2 flex flex-wrap gap-1.5">
                    {candidates.map((s) => (
                      <li key={s.id}>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => add(s.email)}
                          className="inline-flex items-center gap-1 rounded-full border border-dashed border-primary/40 px-3 py-1 text-sm text-primary-ink transition hover:border-primary hover:bg-primary-soft disabled:opacity-50"
                        >
                          <IconPlus size={14} />
                          {s.name} · {s.grade}º
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <form
                className="flex items-end gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  const msg = checkEmail(email, "Informe o e-mail do aluno.");
                  if (msg) return setError(msg);
                  add(email);
                }}
              >
                <div className="min-w-0 flex-1">
                  <TextField
                    id={`inc-${cls.id}`}
                    label="Incluir por e-mail"
                    type="email"
                    inputMode="email"
                    value={email}
                    onChange={setEmail}
                    hint="Para alunos que criaram a conta sozinhos."
                  />
                </div>
                <Button type="submit" variant="secondary" loading={busy} className="mb-[22px]">
                  Incluir
                </Button>
              </form>
            </div>
          )}
          {full && <p className="text-sm text-accent-ink">Esta turma chegou a {cls.max_size} alunos, o máximo que o sistema comporta.</p>}
          {error && <ErrorBox message={error} />}
        </div>
      )}
    </li>
  );
}

function NewClassForm({ teachers, onCreated }: { teachers: User[]; onCreated: (c: SchoolClassInfo) => void }) {
  const [form, setForm] = useState({ name: "", grade: "6", teacher_id: "" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!form.name.trim()) return setError("Dê um nome à turma, como 8º A.");
    setBusy(true);
    setError(null);
    try {
      onCreated(
        await api<SchoolClassInfo>("/api/admin/turmas", {
          method: "POST",
          body: { name: form.name, grade: Number(form.grade), teacher_id: form.teacher_id || null },
        }),
      );
      setForm({ name: "", grade: form.grade, teacher_id: "" });
    } catch (err) {
      setError(formErrorMessage(err, "Não foi possível criar a turma."));
    } finally {
      setBusy(false);
    }
  };
  return (
    <form noValidate onSubmit={submit} className="rounded-2xl border border-dashed border-line p-5">
      <h2 className="text-lg font-semibold text-ink">Nova turma</h2>
      <div className="mt-4 grid gap-4 sm:grid-cols-[1fr_180px_1fr] sm:items-start">
        <TextField id="nt-nome" label="Nome" value={form.name} onChange={(v) => setForm({ ...form, name: v })} placeholder="8º A" error={error && !form.name.trim() ? error : null} />
        <SelectField
          id="nt-ano"
          label="Ano"
          value={form.grade}
          onChange={(v) => setForm({ ...form, grade: v })}
          options={GRADES.map((g) => ({ value: String(g), label: `${g}º ano` }))}
        />
        <SelectField
          id="nt-prof"
          label="Professor"
          value={form.teacher_id}
          onChange={(v) => setForm({ ...form, teacher_id: v })}
          options={[{ value: "", label: "Definir depois" }, ...teachers.map((t) => ({ value: t.id, label: t.name }))]}
        />
      </div>
      {error && form.name.trim() && (
        <div className="mt-3">
          <ErrorBox message={error} />
        </div>
      )}
      <Button type="submit" loading={busy} className="mt-4">
        Criar turma
      </Button>
    </form>
  );
}

/* ---------- Alunos ---------- */

function StudentsTab({ students, classes, onChanged }: { students: SchoolStudent[]; classes: SchoolClassInfo[]; onChanged: () => void }) {
  const [filter, setFilter] = useState<"todos" | "sem_turma" | "autorizacao">("todos");
  const [error, setError] = useState<string | null>(null);
  const shown = useMemo(
    () =>
      students.filter((s) => (filter === "sem_turma" ? s.classes.length === 0 : filter === "autorizacao" ? !s.consent : true)),
    [students, filter],
  );

  const allocate = async (student: SchoolStudent, classId: string) => {
    setError(null);
    try {
      await api(`/api/admin/turmas/${classId}/alunos`, { method: "POST", body: { student_email: student.email } });
      onChanged();
    } catch (e) {
      setError(allocationError(e));
    }
  };

  const filters = [
    { id: "todos", label: "Todos" },
    { id: "sem_turma", label: "Sem turma" },
    { id: "autorizacao", label: "Sem autorização" },
  ] as const;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2" role="group" aria-label="Filtrar alunos">
        {filters.map((f) => (
          <button
            key={f.id}
            type="button"
            aria-pressed={filter === f.id}
            onClick={() => setFilter(f.id)}
            className={`rounded-full border px-3 py-1.5 text-sm font-medium transition ${
              filter === f.id ? "border-primary bg-primary-soft text-primary-strong" : "border-line text-ink-muted hover:text-ink"
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>
      {error && <ErrorBox message={error} />}
      <div className="overflow-x-auto rounded-2xl border border-line bg-surface">
        <table className="w-full min-w-[640px] text-sm">
          <thead>
            <tr className="border-b border-line text-left text-xs text-ink-muted">
              <th className="px-4 py-3 font-medium">Aluno</th>
              <th className="px-4 py-3 font-medium">Ano</th>
              <th className="px-4 py-3 font-medium">Responsável</th>
              <th className="px-4 py-3 font-medium">Turma</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {shown.map((s) => {
              const fitting = classes.filter((c) => c.members.length < c.max_size);
              return (
                <tr key={s.id} className="align-middle">
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-3">
                      <StudentAvatar value={s.avatar} size={32} />
                      <div className="min-w-0">
                        <div className="font-medium text-ink">{s.name}</div>
                        <div className="text-xs text-ink-muted">{s.email}</div>
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3 tabular-nums text-ink">{s.grade}º</td>
                  <td className="px-4 py-3">
                    <div className="text-ink">{s.guardian_name}</div>
                    {!s.consent && <Badge tone="accent">Aguardando autorização</Badge>}
                  </td>
                  <td className="px-4 py-3">
                    {s.classes.length > 0 ? (
                      <span className="text-ink">{s.classes.join(", ")}</span>
                    ) : s.consent && fitting.length > 0 ? (
                      <label className="flex items-center gap-2">
                        <span className="sr-only">Colocar {s.name} na turma</span>
                        <select
                          defaultValue=""
                          onChange={(e) => e.target.value && allocate(s, e.target.value)}
                          className="rounded-lg border border-line bg-surface px-2 py-1.5 text-sm text-ink"
                        >
                          <option value="">Colocar na turma…</option>
                          {fitting.map((c) => (
                            <option key={c.id} value={c.id}>
                              {c.name}
                            </option>
                          ))}
                        </select>
                      </label>
                    ) : (
                      <span className="text-ink-muted">Sem turma</span>
                    )}
                  </td>
                </tr>
              );
            })}
            {shown.length === 0 && (
              <tr>
                <td colSpan={4} className="px-4 py-8 text-center text-ink-muted">
                  Nenhum aluno neste filtro.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-ink-muted">
        Alunos entram na lista quando o professor os cadastra ou quando a escola os inclui numa turma pelo e-mail.
      </p>
    </div>
  );
}

/* ---------- Professores ---------- */

function TeachersTab({ teachers, classes, onCreated }: { teachers: User[]; classes: SchoolClassInfo[]; onCreated: (t: User) => void }) {
  const [values, setValues] = useState({ name: "", birth_date: "", email: "", password: "" });
  const [errors, setErrors] = useState<Record<string, string | null>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [created, setCreated] = useState<string | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const next = {
      name: checkName(values.name),
      birth_date: checkBirthDate(values.birth_date, true, "A conta de professor é só para maiores de 18 anos."),
      email: checkEmail(values.email),
      password: checkNewPassword(values.password),
    };
    setErrors(next);
    setCreated(null);
    if (Object.values(next).some(Boolean)) return;
    setBusy(true);
    setFormError(null);
    try {
      const t = await api<User>("/api/admin/professores", { method: "POST", body: values });
      onCreated(t);
      setCreated(t.name);
      setValues({ name: "", birth_date: "", email: "", password: "" });
    } catch (err) {
      const field = err instanceof ApiError ? FIELD_BY_CODE[err.code] : undefined;
      if (field && err instanceof ApiError) setErrors({ [field]: err.message });
      else setFormError(formErrorMessage(err, "Não foi possível criar a conta."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
      <ul className="divide-y divide-line self-start rounded-2xl border border-line bg-surface">
        {teachers.map((t) => {
          const own = classes.filter((c) => c.teacher?.id === t.id).map((c) => c.name);
          return (
            <li key={t.id} className="px-4 py-3">
              <div className="font-medium text-ink">{t.name}</div>
              <div className="text-xs text-ink-muted">
                {t.email} · {own.length ? `Turmas ${own.join(", ")}` : "Sem turma"}
              </div>
            </li>
          );
        })}
        {teachers.length === 0 && <li className="px-4 py-6 text-center text-sm text-ink-muted">Nenhum professor cadastrado.</li>}
      </ul>
      <form noValidate onSubmit={submit} className="space-y-4 rounded-2xl border border-line bg-surface p-5 shadow-card">
        <h2 className="text-lg font-semibold text-ink">Cadastrar professor</h2>
        <TextField id="pf-nome" label="Nome completo" value={values.name} onChange={(v) => setValues({ ...values, name: v })} error={errors.name} />
        <TextField
          id="pf-nascimento"
          label="Data de nascimento"
          type="date"
          value={values.birth_date}
          onChange={(v) => setValues({ ...values, birth_date: v })}
          error={errors.birth_date}
          max={todayIso()}
          required
          hint="Professor precisa ter 18 anos ou mais."
        />
        <TextField
          id="pf-email"
          label="E-mail"
          type="email"
          inputMode="email"
          value={values.email}
          onChange={(v) => setValues({ ...values, email: v })}
          error={errors.email}
        />
        <TextField
          id="pf-senha"
          label="Senha inicial"
          value={values.password}
          onChange={(v) => setValues({ ...values, password: v })}
          error={errors.password}
          hint="Mínimo de 8 caracteres, com letras e números. Entregue ao professor."
          autoComplete="new-password"
        />
        {formError && <ErrorBox message={formError} />}
        {created && (
          <p role="status" className="rounded-xl border border-green-200 bg-green-50 px-3.5 py-3 text-sm text-green-900">
            Conta de {created} criada.
          </p>
        )}
        <Button type="submit" loading={busy}>
          Cadastrar professor
        </Button>
      </form>
    </div>
  );
}
