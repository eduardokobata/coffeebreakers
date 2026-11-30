import { useEffect, useRef, useState, type FormEvent } from "react";

import { api, ApiError } from "../api";
import type { TutorReply, TutorTurn } from "../types";
import { IconX } from "./icons";
import { MarcoAvatar } from "./Marco";
import { Button } from "./ui";

/* Perguntas prontas: o aluno pequeno nem sempre sabe como começar. */
const STARTERS = ["Por que eu errei?", "Explica de outro jeito", "Me dá um exemplo"];
/* O backend tem o mesmo teto (TUTOR_MAX_MESSAGES); aqui só evita a viagem. */
const MAX_MESSAGES = 8;
const MAX_CHARS = 500;
/* Mesmo texto de AI_NOTICE em backend/app/agents/tutor.py: vem no fim das respostas escritas pela IA. */
const AI_NOTICE = "Resposta gerada por IA, pode conter erros.";

function splitNotice(text: string): [string, boolean] {
  return text.endsWith(AI_NOTICE) ? [text.slice(0, -AI_NOTICE.length).trimEnd(), true] : [text, false];
}

type Status = "idle" | "loading" | "error" | "off" | "limit";

/**
 * Tira-dúvidas com o Marco depois de um erro no quiz.
 * Conversa com POST /api/tutor: o backend conhece a questão, a resposta do aluno e a
 * resolução aprovada, e confere o que a IA escreve antes de devolver.
 */
export function TutorChat({ questionId, nodeId }: { questionId: string; nodeId?: string }) {
  const [open, setOpen] = useState(false);
  const [turns, setTurns] = useState<TutorTurn[]>([]);
  const [draft, setDraft] = useState("");
  const [status, setStatus] = useState<Status>("idle");
  const [problem, setProblem] = useState<string | null>(null);
  const [pending, setPending] = useState<string | null>(null); // mensagem que falhou, para tentar de novo
  const [label, setLabel] = useState<string | null>(null);
  const logRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const asked = turns.filter((t) => t.role === "aluno").length;
  const blocked = status === "off" || status === "limit" || asked >= MAX_MESSAGES;

  useEffect(() => {
    const log = logRef.current;
    if (log) log.scrollTop = log.scrollHeight;
  }, [turns, status]);

  const send = async (raw: string) => {
    const message = raw.trim().slice(0, MAX_CHARS);
    if (!message || status === "loading" || blocked) return;
    setOpen(true);
    setStatus("loading");
    setProblem(null);
    setPending(null);
    const history = turns;
    setTurns([...history, { role: "aluno", text: message }]);
    setDraft("");
    try {
      const res = await api<TutorReply>("/api/tutor", {
        method: "POST",
        body: { question_id: questionId, node_id: nodeId, message, history },
      });
      setTurns([...history, { role: "aluno", text: message }, { role: "tutor", text: res.reply }]);
      setLabel(res.label);
      setStatus(history.filter((t) => t.role === "aluno").length + 1 >= MAX_MESSAGES ? "limit" : "idle");
      window.setTimeout(() => inputRef.current?.focus(), 0);
    } catch (e) {
      setTurns(history); // a pergunta volta para o campo, nada se perde
      if (e instanceof ApiError && e.status === 501) {
        setStatus("off");
        setProblem("O tira-dúvidas está desligado agora. A resolução acima continua valendo, e o professor pode ajudar.");
      } else if (e instanceof ApiError && e.status === 422) {
        setStatus("limit");
        setProblem(e.message);
      } else {
        setStatus("error");
        setPending(message);
        setDraft(message);
        setProblem("Não consegui falar com o Marco agora. Confira a internet e tente de novo.");
      }
    }
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    send(draft);
  };

  if (!open) {
    return (
      <section aria-labelledby={`tutor-${questionId}`} className="m-rise rounded-2xl border border-primary/20 bg-primary-soft/70 p-4">
        <div className="flex items-start gap-3">
          <MarcoAvatar size={44} />
          <div className="min-w-0 flex-1">
            <h3 id={`tutor-${questionId}`} className="font-semibold text-ink">
              Ficou com dúvida?
            </h3>
            <p className="mt-0.5 text-sm text-ink-muted">Pergunte ao Marco. Ele mostra, passo a passo, por que a resposta é essa.</p>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {STARTERS.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => send(s)}
              className="m-btn m-press min-h-[44px] rounded-full border border-primary/25 bg-surface px-3.5 py-2 text-sm font-medium text-primary-ink hover:border-primary/50"
            >
              {s}
            </button>
          ))}
          <Button
            variant="ghost"
            className="min-h-[44px]"
            onClick={() => {
              setOpen(true);
              window.setTimeout(() => inputRef.current?.focus(), 0);
            }}
          >
            Escrever minha dúvida
          </Button>
        </div>
      </section>
    );
  }

  return (
    <section aria-labelledby={`tutor-${questionId}`} className="m-page overflow-hidden rounded-2xl border border-primary/20 bg-primary-soft/50">
      <div className="flex items-center gap-3 border-b border-primary/15 px-4 py-3">
        <MarcoAvatar size={36} />
        <div className="min-w-0 flex-1">
          <h3 id={`tutor-${questionId}`} className="font-semibold text-ink">
            Tira-dúvidas do Marco
          </h3>
          <p className="text-xs text-ink-muted">Sobre esta questão</p>
        </div>
        <button
          type="button"
          onClick={() => setOpen(false)}
          aria-label="Fechar o tira-dúvidas"
          className="grid h-10 w-10 place-items-center rounded-xl text-ink-muted transition hover:bg-surface hover:text-ink"
        >
          <IconX />
        </button>
      </div>

      <div ref={logRef} role="log" aria-live="polite" aria-label="Conversa com o Marco" className="max-h-80 space-y-3 overflow-y-auto px-4 py-4">
        {turns.length === 0 && status !== "loading" && (
          <p className="text-sm text-ink-muted">Conte o que ficou confuso. Pode ser uma palavra da questão, uma conta ou o jeito de pensar.</p>
        )}
        {turns.map((t, i) => {
          const [text, byAI] = splitNotice(t.text);
          return t.role === "aluno" ? (
            <div key={i} className="m-bubble-me flex justify-end">
              <p className="max-w-[85%] whitespace-pre-line rounded-2xl rounded-br-md bg-primary px-3.5 py-2.5 text-[0.9375rem] text-white">
                <span className="sr-only">Você: </span>
                {t.text}
              </p>
            </div>
          ) : (
            <div key={i} className="m-bubble-them flex items-end gap-2">
              <MarcoAvatar size={28} />
              <div className="max-w-[85%] rounded-2xl rounded-bl-md border border-line/70 bg-surface px-3.5 py-2.5 text-[0.9375rem] leading-relaxed text-ink">
                <p className="whitespace-pre-line">
                  <span className="sr-only">Marco: </span>
                  {text}
                </p>
                {byAI && <p className="mt-1.5 text-xs italic text-ink-muted">{AI_NOTICE}</p>}
              </div>
            </div>
          );
        })}
        {status === "loading" && (
          <div className="m-bubble-them flex items-end gap-2" role="status">
            <MarcoAvatar size={28} />
            <span className="m-typing inline-flex items-center gap-1 rounded-2xl rounded-bl-md border border-line/70 bg-surface px-3.5 py-3">
              <span className="sr-only">O Marco está escrevendo…</span>
              {[0, 1, 2].map((d) => (
                <span key={d} aria-hidden className="h-1.5 w-1.5 rounded-full bg-ink-muted" />
              ))}
            </span>
          </div>
        )}
      </div>

      {problem && (
        <div role="alert" className="mx-4 mb-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
          <span>{problem}</span>
          {status === "error" && pending && (
            <Button variant="secondary" className="py-1.5" onClick={() => send(pending)}>
              Tentar de novo
            </Button>
          )}
        </div>
      )}

      {!blocked ? (
        <form onSubmit={submit} className="border-t border-primary/15 bg-surface/60 px-4 py-3">
          {turns.length > 0 && (
            <div className="mb-2 flex flex-wrap gap-1.5">
              {STARTERS.slice(1).map((s) => (
                <button
                  key={s}
                  type="button"
                  disabled={status === "loading"}
                  onClick={() => send(s)}
                  className="m-btn min-h-[36px] rounded-full border border-line bg-surface px-3 text-xs font-medium text-ink-muted hover:border-primary/40 hover:text-ink disabled:opacity-50"
                >
                  {s}
                </button>
              ))}
            </div>
          )}
          <div className="flex items-end gap-2">
            <label htmlFor={`duvida-${questionId}`} className="sr-only">
              Sua dúvida
            </label>
            <textarea
              id={`duvida-${questionId}`}
              ref={inputRef}
              rows={2}
              maxLength={MAX_CHARS}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  send(draft);
                }
              }}
              placeholder="Escreva sua dúvida…"
              className="min-h-[44px] flex-1 resize-none rounded-xl border-2 border-line/80 bg-surface px-3 py-2 text-[0.9375rem] text-ink transition-colors focus:border-primary focus:outline-none focus:ring-4 focus:ring-primary/15"
            />
            <Button type="submit" loading={status === "loading"} disabled={!draft.trim()} className="min-h-[44px]">
              Enviar
            </Button>
          </div>
        </form>
      ) : (
        status !== "off" && !problem && (
          <p className="border-t border-primary/15 px-4 py-3 text-sm text-ink-muted">
            Já conversamos bastante sobre esta questão. Siga para a próxima, e se a dúvida continuar, leve para o professor.
          </p>
        )
      )}

      {label && (
        <p className="px-4 pb-3 text-xs text-ink-muted">
          {label} Se algo parecer estranho, avise o professor.
        </p>
      )}
    </section>
  );
}
