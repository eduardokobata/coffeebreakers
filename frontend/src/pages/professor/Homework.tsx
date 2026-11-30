import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { api, ApiError, getToken } from "../../api";
import { TrustLabel } from "../../components/content";
import { Button, Card, ErrorBox, Spinner } from "../../components/ui";
import { DISCIPLINES, useApi } from "../../hooks";
import type { HomeworkDetail, HomeworkItemDraft, HomeworkSummary, SchoolClassInfo, TreeChapter } from "../../types";

export function HomeworkList() {
  const { data, error, loading } = useApi<HomeworkSummary[]>("/api/professor/tarefas");
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold">Tarefas de casa</h1>
        <Link to="/professor/tarefas/nova">
          <Button>+ Nova tarefa</Button>
        </Link>
      </div>
      {data.map((h) => (
        <Link key={h.id} to={`/professor/tarefas/${h.id}`} className="block">
          <Card className="hover:border-primary">
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="font-semibold">{h.title}</div>
                <div className="text-xs text-slate-600">
                  {h.class ? `Turma ${h.class.name}` : "Alunos selecionados"} · {h.items} questões
                  {h.due_date && ` · entrega ${new Date(h.due_date + "T12:00").toLocaleDateString("pt-BR")}`}
                  {h.source === "upload" && " · enviada por arquivo"}
                </div>
              </div>
              <span className="shrink-0 text-sm tabular-nums">
                {h.completed}/{h.targets}
              </span>
            </div>
          </Card>
        </Link>
      ))}
    </div>
  );
}

function useNodeOptions() {
  const [options, setOptions] = useState<{ discipline: string; chapter: string; id: string; title: string }[]>([]);
  useEffect(() => {
    Promise.all(DISCIPLINES.map((d) => api<TreeChapter[]>(`/api/grafo/${d.id}/arvore`).then((t) => ({ d, t })))).then((all) =>
      setOptions(
        all.flatMap(({ d, t }) =>
          t.flatMap((ch) => ch.sections.flatMap((s) => s.nodes.map((n) => ({ discipline: d.title, chapter: ch.title, id: n.id, title: n.title })))),
        ),
      ),
    );
  }, []);
  return options;
}

const EMPTY_ITEM: HomeworkItemDraft = { stem: "", kind: "multipla_escolha", options: ["", ""], answer: "", difficulty: 3, skills: [] };

function ItemEditor({
  item,
  index,
  nodes,
  onChange,
  onRemove,
}: {
  item: HomeworkItemDraft;
  index: number;
  nodes: ReturnType<typeof useNodeOptions>;
  onChange: (i: HomeworkItemDraft) => void;
  onRemove: () => void;
}) {
  const set = (patch: Partial<HomeworkItemDraft>) => onChange({ ...item, ...patch });
  const input = "w-full rounded-lg border border-slate-300 px-2 py-1.5 text-sm";
  return (
    <Card className="space-y-2">
      <div className="flex items-center justify-between">
        <span className="font-semibold">Questão {index + 1}</span>
        <button onClick={onRemove} className="text-xs text-red-700">
          Remover
        </button>
      </div>
      <textarea className={input} rows={2} placeholder="Enunciado" value={item.stem} onChange={(e) => set({ stem: e.target.value })} />
      <div className="flex gap-2">
        <select
          className={input}
          value={item.kind}
          onChange={(e) => {
            const kind = e.target.value as HomeworkItemDraft["kind"];
            set({ kind, options: kind === "multipla_escolha" ? item.options ?? ["", ""] : null, answer: "" });
          }}
        >
          <option value="multipla_escolha">Múltipla escolha</option>
          <option value="numerica">Resposta numérica</option>
        </select>
        <select className={input} value={item.difficulty} onChange={(e) => set({ difficulty: Number(e.target.value) })}>
          {[1, 2, 3, 4, 5].map((d) => (
            <option key={d} value={d}>
              Dificuldade {d}
            </option>
          ))}
        </select>
      </div>
      {item.kind === "multipla_escolha" ? (
        <div className="space-y-1">
          <div className="text-xs text-slate-600">Alternativas (marque o gabarito)</div>
          {(item.options ?? []).map((opt, i) => (
            <div key={i} className="flex items-center gap-2">
              <input
                type="radio"
                name={`gab-${index}`}
                checked={!!opt && item.answer === opt}
                onChange={() => set({ answer: opt })}
                aria-label={`gabarito: alternativa ${i + 1}`}
              />
              <input
                className={input}
                value={opt}
                placeholder={`Alternativa ${String.fromCharCode(65 + i)}`}
                onChange={(e) => {
                  const options = [...(item.options ?? [])];
                  const wasAnswer = item.answer === options[i];
                  options[i] = e.target.value;
                  set({ options, answer: wasAnswer ? e.target.value : item.answer });
                }}
              />
            </div>
          ))}
          <button className="text-xs text-primary-strong" onClick={() => set({ options: [...(item.options ?? []), ""] })}>
            + alternativa
          </button>
        </div>
      ) : (
        <input className={input} placeholder="Gabarito (ex.: 3/4 ou 0,75)" value={item.answer ?? ""} onChange={(e) => set({ answer: e.target.value })} />
      )}
      <div className="space-y-1">
        <div className="text-xs text-slate-600">Habilidades BNCC (peso 2 = principal, 1 = secundária)</div>
        {item.skills.map((s, i) => (
          <div key={i} className="flex gap-2">
            <select
              className={input}
              value={s.node_id}
              onChange={(e) => set({ skills: item.skills.map((x, j) => (j === i ? { ...x, node_id: e.target.value } : x)) })}
            >
              <option value="">Escolha a habilidade…</option>
              {DISCIPLINES.map((d) => (
                <optgroup key={d.id} label={d.title}>
                  {nodes
                    .filter((n) => n.discipline === d.title)
                    .map((n) => (
                      <option key={n.id} value={n.id}>
                        {n.id} · {n.title}
                      </option>
                    ))}
                </optgroup>
              ))}
            </select>
            <select
              className="rounded-lg border border-slate-300 px-2 text-sm"
              value={s.weight}
              onChange={(e) => set({ skills: item.skills.map((x, j) => (j === i ? { ...x, weight: Number(e.target.value) } : x)) })}
              aria-label="peso"
            >
              <option value={2}>peso 2</option>
              <option value={1}>peso 1</option>
            </select>
            <button className="text-xs text-red-700" onClick={() => set({ skills: item.skills.filter((_, j) => j !== i) })}>
              ✕
            </button>
          </div>
        ))}
        {item.skills.length < 3 && (
          <button
            className="text-xs text-primary-strong"
            onClick={() => set({ skills: [...item.skills, { node_id: "", weight: item.skills.length ? 1 : 2 }] })}
          >
            + habilidade
          </button>
        )}
      </div>
    </Card>
  );
}

export function HomeworkNew() {
  const navigate = useNavigate();
  const classes = useApi<SchoolClassInfo[]>("/api/professor/turmas");
  const nodes = useNodeOptions();
  const [title, setTitle] = useState("");
  const [classId, setClassId] = useState("");
  const [due, setDue] = useState("");
  const [items, setItems] = useState<HomeworkItemDraft[]>([{ ...EMPTY_ITEM }]);
  const [source, setSource] = useState<"formulario" | "upload">("formulario");
  const [ocr, setOcr] = useState<{ text: string; engine: string; simulated: boolean } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const upload = async (file: File) => {
    setBusy(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch("/api/professor/tarefas/upload", {
        method: "POST",
        headers: { Authorization: `Bearer ${getToken()}` },
        body: form,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data?.detail?.message ?? "Falha no upload");
      setItems(data.items.map((i: HomeworkItemDraft) => ({ ...i, answer: "", options: i.options ?? null })));
      setOcr({ text: data.ocr_text, engine: data.engine, simulated: data.simulated });
      setSource("upload");
      if (!title) setTitle(file.name.replace(/\.[^.]+$/, ""));
    } catch (e) {
      setError(String((e as Error).message));
    } finally {
      setBusy(false);
    }
  };

  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      const res = await api<HomeworkDetail>("/api/professor/tarefas", {
        method: "POST",
        body: {
          title,
          class_id: classId || null,
          due_date: due || null,
          source,
          ocr_text: ocr?.text ?? null,
          items: items.map((i) => ({ ...i, skills: i.skills.filter((s) => s.node_id) })),
        },
      });
      navigate(`/professor/tarefas/${res.id}`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  const input = "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm";
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-bold">Nova tarefa de casa</h1>
      <Card className="space-y-3">
        <input className={input} placeholder="Título" value={title} onChange={(e) => setTitle(e.target.value)} />
        <div className="flex gap-2">
          <select className={input} value={classId} onChange={(e) => setClassId(e.target.value)}>
            <option value="">Escolha a turma…</option>
            {classes.data?.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
          <input className={input} type="date" value={due} onChange={(e) => setDue(e.target.value)} aria-label="data de entrega" />
        </div>
        <p className="text-xs text-slate-500">Só alunos com consentimento do responsável recebem a tarefa.</p>
      </Card>

      <Card>
        <h2 className="font-semibold">Já tem a folha pronta?</h2>
        <p className="mt-1 text-sm text-slate-600">
          Envie uma foto, PDF ou .txt. O OCR lê o texto e separa as questões; você confere, escolhe a habilidade e informa o
          gabarito (a IA nunca escreve gabaritos).
        </p>
        <input
          type="file"
          accept=".txt,.md,image/*,application/pdf"
          className="mt-2 text-sm"
          disabled={busy}
          onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])}
        />
        {ocr && (
          <details className="mt-2 text-xs text-slate-600" open>
            <summary>
              Texto lido ({ocr.engine}){ocr.simulated && " — OCR simulado nesta PoC"}
            </summary>
            <pre className="mt-1 whitespace-pre-wrap rounded-lg bg-slate-50 p-2">{ocr.text}</pre>
          </details>
        )}
      </Card>

      {items.map((it, i) => (
        <ItemEditor
          key={i}
          index={i}
          item={it}
          nodes={nodes}
          onChange={(n) => setItems(items.map((x, j) => (j === i ? n : x)))}
          onRemove={() => setItems(items.filter((_, j) => j !== i))}
        />
      ))}
      <Button variant="secondary" onClick={() => setItems([...items, { ...EMPTY_ITEM, options: ["", ""] }])}>
        + Adicionar questão
      </Button>
      {error && <ErrorBox message={error} />}
      <Button className="w-full" disabled={busy || !title || !classId || !items.length} onClick={save}>
        Publicar tarefa
      </Button>
    </div>
  );
}

export function HomeworkView() {
  const { id } = useParams();
  const { data, error, loading } = useApi<HomeworkDetail>(`/api/professor/tarefas/${id}`);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;
  return (
    <div className="space-y-4">
      <Link to="/professor/tarefas" className="text-sm text-primary-strong">
        ← Tarefas
      </Link>
      <Card>
        <div className="flex items-start justify-between gap-2">
          <h1 className="text-xl font-bold">{data.title}</h1>
          <TrustLabel item={{ trust: "professor", label: data.label }} />
        </div>
        <p className="text-sm text-slate-600">
          {data.class ? `Turma ${data.class.name}` : "Alunos selecionados"} · {data.completed} de {data.targets} concluíram
          {data.correct_rate !== null && ` · ${Math.round(data.correct_rate * 100)}% de acertos`}
        </p>
      </Card>
      {data.questions.map((q) => (
        <Card key={q.id}>
          <div className="text-sm font-semibold">
            {q.position + 1}. {q.stem}
          </div>
          <div className="mt-1 text-xs text-slate-600">
            Gabarito: <strong>{q.answer}</strong> · {q.skills.map((s) => `${s.node_id} (peso ${s.weight})`).join(", ")}
            {q.correct_rate !== null && ` · ${Math.round(q.correct_rate * 100)}% de acertos`}
          </div>
          <div className="mt-2 flex flex-wrap gap-1">
            {data.students.map((s) => {
              const r = q.results[s.id];
              return (
                <span
                  key={s.id}
                  title={r ? `resposta: ${r.response}` : "ainda não respondeu"}
                  className={`rounded-full border px-2 py-0.5 text-[0.6875rem] ${
                    !r ? "border-slate-200 text-slate-500" : r.correct ? "border-green-200 bg-green-50 text-green-900" : "border-amber-200 bg-amber-50 text-amber-900"
                  }`}
                >
                  {!r ? "…" : r.correct ? "✓" : "✗"} {s.name.split(" ")[0]}
                </span>
              );
            })}
          </div>
        </Card>
      ))}
    </div>
  );
}
