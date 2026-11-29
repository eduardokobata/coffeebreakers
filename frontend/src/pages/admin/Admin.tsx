import { useState } from "react";

import { api, ApiError } from "../../api";
import { Button, Card, ErrorBox, Spinner } from "../../components/ui";
import { useApi } from "../../hooks";
import type { SchoolClassInfo, User } from "../../types";

function ClassCard({ cls, onChange }: { cls: SchoolClassInfo; onChange: (c: SchoolClassInfo) => void }) {
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const add = async () => {
    setBusy(true);
    setError(null);
    try {
      onChange(await api<SchoolClassInfo>(`/api/admin/turmas/${cls.id}/alunos`, { method: "POST", body: { student_email: email } }));
      setEmail("");
    } catch (e) {
      if (e instanceof ApiError && e.code === "consentimento_necessario")
        setError("O responsável ainda não autorizou o uso do app por esta criança. Peça à família que autorize na conta de responsável.");
      else setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const remove = async (sid: string) => {
    onChange(await api<SchoolClassInfo>(`/api/admin/turmas/${cls.id}/alunos/${sid}`, { method: "DELETE" }));
  };

  return (
    <Card>
      <div className="flex items-baseline justify-between">
        <h2 className="text-lg font-semibold">{cls.name}</h2>
        <span className="text-sm tabular-nums text-slate-600">
          {cls.members.length}/{cls.max_size} alunos
        </span>
      </div>
      <p className="text-xs text-slate-500">{cls.teacher ? `Professora: ${cls.teacher.name}` : "Sem professor(a)"}</p>
      <ul className="mt-2 flex flex-wrap gap-1">
        {cls.members.map((m) => (
          <li key={m.id} className="inline-flex items-center gap-1 rounded-full border border-slate-200 px-2 py-0.5 text-xs">
            {m.name}
            <button onClick={() => remove(m.id)} className="text-slate-400 hover:text-red-700" aria-label={`remover ${m.name}`}>
              ✕
            </button>
          </li>
        ))}
      </ul>
      <div className="mt-3 flex gap-2">
        <input
          className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          placeholder="E-mail do aluno (ex.: pedro@aluno.demo)"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <Button disabled={busy || !email || cls.members.length >= cls.max_size} onClick={add}>
          Adicionar
        </Button>
      </div>
      {error && <div className="mt-2"><ErrorBox message={error} /></div>}
      <p className="mt-2 text-[11px] text-slate-500">
        Não há códigos de entrada: a escola monta a lista. Só entram alunos cujo responsável já autorizou.
      </p>
    </Card>
  );
}

export function AdminHome() {
  const classes = useApi<SchoolClassInfo[]>("/api/admin/turmas");
  const teachers = useApi<User[]>("/api/admin/professores");
  const [form, setForm] = useState({ name: "", grade: 6, teacher_id: "" });
  if (classes.loading) return <Spinner />;
  if (classes.error || !classes.data) return <ErrorBox message={classes.error?.message ?? "Erro"} />;
  const update = (c: SchoolClassInfo) => classes.setData(classes.data!.map((x) => (x.id === c.id ? c : x)));
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-bold">Turmas da escola</h1>
      {classes.data.map((c) => (
        <ClassCard key={c.id} cls={c} onChange={update} />
      ))}
      <Card className="space-y-2">
        <h2 className="font-semibold">Nova turma</h2>
        <div className="flex gap-2">
          <input
            className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            placeholder="Nome (ex.: 8º A)"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
          />
          <select className="rounded-lg border border-slate-300 px-2 text-sm" value={form.grade} onChange={(e) => setForm({ ...form, grade: Number(e.target.value) })}>
            {[6, 7, 8, 9].map((g) => (
              <option key={g} value={g}>
                {g}º ano
              </option>
            ))}
          </select>
        </div>
        <select className="w-full rounded-lg border border-slate-300 px-2 py-2 text-sm" value={form.teacher_id} onChange={(e) => setForm({ ...form, teacher_id: e.target.value })}>
          <option value="">Professor(a)…</option>
          {teachers.data?.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name}
            </option>
          ))}
        </select>
        <Button
          disabled={!form.name}
          onClick={async () => {
            const c = await api<SchoolClassInfo>("/api/admin/turmas", { method: "POST", body: { ...form, teacher_id: form.teacher_id || null } });
            classes.setData([...classes.data!, c]);
            setForm({ name: "", grade: 6, teacher_id: "" });
          }}
        >
          Criar turma (até 20 alunos)
        </Button>
      </Card>
    </div>
  );
}
