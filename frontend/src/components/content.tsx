import { useEffect, useRef, useState } from "react";

import { api } from "../api";
import { bestVoice, preloadVoices, speak, speechSupported, stopSpeaking } from "../lib/speech";
import type { ContentItem } from "../types";
import { Button } from "./ui";

const TRUST_STYLE: Record<string, string> = {
  aprovado: "border-green-200 bg-green-50 text-green-900",
  gerado_validado: "border-sky-200 bg-sky-50 text-sky-900",
  gerado_nao_validado: "border-amber-200 bg-amber-50 text-amber-900",
  professor: "border-sky-200 bg-sky-50 text-sky-900",
};
const TRUST_ICON: Record<string, string> = {
  aprovado: "✓",
  gerado_validado: "✓",
  gerado_nao_validado: "⚠",
  professor: "✎",
};

/** Rótulo de confiança, exibido acima do conteúdo. */
export function TrustLabel({ item }: { item: Pick<ContentItem, "trust" | "label"> }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[0.6875rem] font-medium ${
        TRUST_STYLE[item.trust] ?? "border-slate-200 bg-slate-50 text-slate-700"
      }`}
    >
      <span aria-hidden>{TRUST_ICON[item.trust] ?? "•"}</span>
      {item.label}
    </span>
  );
}

/** Narração com a voz do navegador (pt-BR). O roteiro é o texto exibido. Ver lib/speech.ts. */
export function ListenButton({ text }: { text: string }) {
  const [speaking, setSpeaking] = useState(false);
  const [voiceName, setVoiceName] = useState<string | null>(null);
  const supported = speechSupported();
  useEffect(() => {
    if (!supported) return;
    preloadVoices();
    const t = setTimeout(() => setVoiceName(bestVoice()?.name ?? null), 300);
    return () => clearTimeout(t);
  }, [supported]);
  // Para a própria fala ao sair da tela ou quando o texto muda (outra variante de explicação).
  const speakingRef = useRef(false);
  speakingRef.current = speaking;
  useEffect(() => () => {
    if (speakingRef.current) stopSpeaking();
  }, [text]);
  if (!supported) return null;
  const toggle = () => {
    if (speaking) {
      stopSpeaking();
      return;
    }
    setVoiceName(bestVoice()?.name ?? null);
    setSpeaking(true);
    speak(text, () => setSpeaking(false));
  };
  return (
    <button
      onClick={toggle}
      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2 py-1 text-xs text-slate-700 hover:bg-slate-50"
      title={voiceName ? `Narração gerada automaticamente · voz: ${voiceName}` : "Narração gerada automaticamente"}
      aria-pressed={speaking}
    >
      <span aria-hidden>{speaking ? "■" : "🔊"}</span>
      {speaking ? "Parar" : "Ouvir"}
    </button>
  );
}

export function FlagButton({ contentItemId, questionId }: { contentItemId?: string; questionId?: string }) {
  const [state, setState] = useState<"idle" | "open" | "sent">("idle");
  const [reason, setReason] = useState("");
  const send = async () => {
    await api("/api/conteudo/sinalizar", {
      method: "POST",
      body: { content_item_id: contentItemId, question_id: questionId, reason: reason || null },
    });
    setState("sent");
  };
  if (state === "sent") return <span className="text-xs text-slate-500">Recebido. Um professor vai revisar.</span>;
  if (state === "open")
    return (
      <div className="mt-2 flex w-full flex-col gap-2 rounded-xl bg-slate-50 p-2">
        <textarea
          className="w-full rounded-lg border border-slate-300 p-2 text-sm"
          rows={2}
          placeholder="O que parece errado? (opcional)"
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
        <div className="flex gap-2">
          <Button onClick={send}>Enviar</Button>
          <Button variant="ghost" onClick={() => setState("idle")}>
            Cancelar
          </Button>
        </div>
      </div>
    );
  return (
    <button onClick={() => setState("open")} className="text-xs text-slate-500 underline-offset-2 hover:underline">
      ⚑ Isto parece errado
    </button>
  );
}

export function ContentBody({ item }: { item: ContentItem }) {
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <TrustLabel item={item} />
        <ListenButton text={item.body} />
      </div>
      {item.fallback && (
        <p className="text-xs text-slate-500">
          A versão {item.requested_variant} ainda não passou na verificação; mostrando a explicação aprovada.
        </p>
      )}
      <p className="whitespace-pre-line leading-relaxed text-slate-800">{item.body}</p>
      <FlagButton contentItemId={item.id} />
    </div>
  );
}

const VARIANT_LABEL: Record<string, string> = { curta: "Curta", padrao: "Padrão", aprofundada: "Aprofundada" };

export function ExplanationCard({ nodeId, initial }: { nodeId: string; initial: ContentItem }) {
  const [item, setItem] = useState(initial);
  const [loading, setLoading] = useState(false);
  useEffect(() => setItem(initial), [initial]);
  const choose = async (variant: string) => {
    setLoading(true);
    try {
      setItem(await api<ContentItem>(`/api/conteudo/${nodeId}/explicacao?variante=${variant}`));
    } finally {
      setLoading(false);
    }
  };
  const active = item.requested_variant ?? item.variant;
  return (
    <div className="space-y-3">
      <div className="flex gap-1 rounded-xl bg-slate-100 p-1" role="tablist" aria-label="Profundidade da explicação">
        {Object.entries(VARIANT_LABEL).map(([v, label]) => (
          <button
            key={v}
            role="tab"
            aria-selected={active === v}
            onClick={() => choose(v)}
            className={`flex-1 rounded-lg px-2 py-1.5 text-xs font-semibold ${
              active === v ? "bg-surface text-slate-900 shadow-sm" : "text-slate-600"
            }`}
          >
            {label}
          </button>
        ))}
      </div>
      <div className={loading ? "opacity-50" : ""}>
        <ContentBody item={item} />
      </div>
    </div>
  );
}
