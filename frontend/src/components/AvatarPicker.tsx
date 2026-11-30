import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

import { api, ApiError } from "../api";
import { useAuth } from "../auth";
import type { Achievements, SkinInfo } from "../types";
import { IconX } from "./icons";
import { avatarName, Chispas, ChispaIcon, MarcoAvatar, parseAvatar, SKIN_INFO, type SkinId, type Variant } from "./Marco";
import { BarFill, Button, ErrorBox } from "./ui";

/**
 * Troca da foto de perfil do aluno. A foto é sempre o Marcobô com uma skin, num dos dois
 * desenhos da skin (mostrados sem legenda): não há envio de arquivo, câmera nem link externo
 * (o backend também recusa).
 * Skins bloqueadas aparecem em silhueta, com o total de Chispas que falta.
 */
export function AvatarPicker({
  data,
  onClose,
  onSaved,
}: {
  data: Achievements;
  onClose: () => void;
  onSaved: (next: Achievements) => void;
}) {
  const { refresh } = useAuth();
  const current = parseAvatar(data.avatar);
  const [choice, setChoice] = useState<{ skin: SkinId; variant: Variant }>(current);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const dialog = useRef<HTMLDivElement>(null);
  const opener = useRef<Element | null>(null);
  const closeRef = useRef(onClose);
  closeRef.current = onClose;

  const skins = data.skins.filter((s): s is SkinInfo & { id: SkinId } => s.id in SKIN_INFO);
  const chosen = skins.find((s) => s.id === choice.skin);
  const isCurrent = choice.skin === current.skin && choice.variant === current.variant;

  // Diálogo modal: foco entra, Esc fecha, a página de trás não rola e o foco volta ao fechar.
  useEffect(() => {
    opener.current = document.activeElement;
    dialog.current?.querySelector<HTMLElement>("[data-autofocus]")?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") closeRef.current();
      if (e.key === "Tab" && dialog.current) {
        const items = dialog.current.querySelectorAll<HTMLElement>("button:not([disabled]), [href], [tabindex='0']");
        const first = items[0];
        const last = items[items.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last?.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first?.focus();
        }
      }
    };
    document.addEventListener("keydown", onKey);
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = overflow;
      (opener.current as HTMLElement | null)?.focus?.();
    };
  }, []);

  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      const next = await api<Achievements>("/api/alunos/eu/avatar", {
        method: "PUT",
        body: { avatar: `${choice.skin}-${choice.variant}` },
      });
      onSaved(next);
      await refresh(); // o cabeçalho passa a mostrar a foto nova
      onClose();
    } catch (e) {
      setError(e instanceof ApiError ? e.message.charAt(0).toUpperCase() + e.message.slice(1) : "Não foi possível trocar a foto agora.");
    } finally {
      setBusy(false);
    }
  };

  // Portal no <body>: um ancestral com transform (animação de troca de tela) prenderia o "fixed".
  return createPortal(
    <div className="fixed inset-0 z-50 flex items-end justify-center sm:items-center sm:p-6" role="presentation">
      <div className="absolute inset-0 bg-black/55 backdrop-blur-[2px]" onClick={onClose} aria-hidden />
      <div
        ref={dialog}
        role="dialog"
        aria-modal="true"
        aria-labelledby="foto-titulo"
        className="m-drop relative flex max-h-[92vh] w-full max-w-3xl flex-col overflow-hidden rounded-t-3xl bg-surface shadow-lift sm:rounded-3xl"
      >
        <div className="flex items-start justify-between gap-4 border-b border-line/70 px-5 py-4 sm:px-7">
          <div>
            <h2 id="foto-titulo" className="text-xl font-semibold text-ink">
              Escolha sua foto de perfil
            </h2>
            <p className="mt-0.5 text-sm text-ink-muted">Sua foto é sempre o Marcobô. Escolha a skin e o desenho de que mais gostar.</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar"
            data-autofocus
            className="grid h-10 w-10 shrink-0 place-items-center rounded-xl text-ink-muted transition hover:bg-raised hover:text-ink"
          >
            <IconX />
          </button>
        </div>

        <div className="overflow-y-auto px-5 py-5 sm:px-7">
          {/* Regras, sempre à vista antes da grade. */}
          <div className="grid gap-3 sm:grid-cols-2">
            <section className="relative overflow-hidden rounded-2xl bg-accent-soft p-4 pl-5" aria-labelledby="regra-skins">
              <span aria-hidden className="absolute inset-y-0 left-0 w-1.5 bg-accent" />
              <h3 id="regra-skins" className="flex items-center gap-1.5 font-semibold text-ink">
                <ChispaIcon size={18} /> Como ganhar novas skins
              </h3>
              <p className="mt-1 text-sm font-semibold text-ink">
                A única forma de ganhar mais skins é fazendo as tarefas e ganhando mais Chispas.
              </p>
              <p className="mt-1 text-sm text-ink-muted">
                As Chispas vêm de questões respondidas, tarefas de casa, minijogos terminados e habilidades concluídas.
              </p>
            </section>
            <section className="rounded-2xl bg-raised p-4" aria-labelledby="regra-foto">
              <h3 id="regra-foto" className="flex items-center gap-1.5 font-semibold text-ink">
                <svg aria-hidden viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2">
                  <rect x="5" y="11" width="14" height="9" rx="2" />
                  <path d="M8 11V8a4 4 0 0 1 8 0v3" />
                </svg>
                Sem fotos próprias
              </h3>
              <p className="mt-1 text-sm text-ink-muted">
                Não é possível enviar foto, usar a câmera nem colar link de imagem. Aqui ninguém precisa mostrar o rosto: quem
                aparece é o Marcobô.
              </p>
            </section>
          </div>

          {/* Prévia da escolha. */}
          <div className="mt-5 flex flex-wrap items-center gap-5 rounded-3xl border border-line/70 p-4 sm:p-5">
            <MarcoAvatar skin={choice.skin} variant={choice.variant} size={104} locked={!chosen?.unlocked} title={avatarName(choice.skin, choice.variant)} />
            <div className="min-w-0 flex-1">
              <div className="text-lg font-semibold text-ink">{avatarName(choice.skin, choice.variant)}</div>
              <p className="mt-0.5 text-sm text-ink-muted">{SKIN_INFO[choice.skin].tagline}</p>
              {chosen && !chosen.unlocked && (
                <p className="mt-2 text-sm font-medium text-accent-ink">
                  Bloqueada: faltam {chosen.missing} Chispas para liberar.
                </p>
              )}
            </div>
            <Button onClick={save} loading={busy} disabled={busy || isCurrent || !chosen?.unlocked} className="w-full sm:w-auto">
              {isCurrent ? "Foto atual" : "Usar esta foto"}
            </Button>
          </div>
          {error && (
            <div className="mt-3">
              <ErrorBox message={error} />
            </div>
          )}

          <ul className="mt-5 grid gap-3 sm:grid-cols-2" aria-label="Skins do Marcobô">
            {skins.map((s) => (
              <li key={s.id} className={`rounded-2xl border p-4 ${s.unlocked ? "border-line/70 bg-surface" : "border-dashed border-line bg-raised/50"}`}>
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <h3 className="font-semibold text-ink">{SKIN_INFO[s.id].name}</h3>
                  {s.unlocked ? (
                    <span className="rounded-full bg-primary-soft px-2 py-0.5 text-xs font-semibold text-primary-ink">Liberada</span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-surface px-2 py-0.5 text-xs font-semibold text-ink-muted">
                      🔒 <Chispas value={s.chispas} /> · nível {s.level}
                    </span>
                  )}
                </div>
                <div className="mt-3 grid grid-cols-2 gap-2" role="radiogroup" aria-label={`Versões do ${SKIN_INFO[s.id].name}`}>
                  {(["p", "f"] as Variant[]).map((v) => {
                    const selected = choice.skin === s.id && choice.variant === v;
                    return (
                      <button
                        key={v}
                        type="button"
                        role="radio"
                        aria-checked={selected}
                        aria-label={`${avatarName(s.id)}, desenho ${v === "p" ? 1 : 2} de 2${s.unlocked ? "" : ", bloqueada"}`}
                        onClick={() => setChoice({ skin: s.id, variant: v })}
                        className={`m-btn flex flex-col items-center gap-1.5 rounded-xl border-2 p-2 ${
                          selected ? "border-accent bg-accent-soft/60" : "border-transparent hover:bg-raised"
                        }`}
                      >
                        <MarcoAvatar skin={s.id} variant={v} size={72} locked={!s.unlocked} />
                      </button>
                    );
                  })}
                </div>
                {!s.unlocked && (
                  <div className="mt-3">
                    <div className="flex justify-between text-xs text-ink-muted">
                      <span>Faltam {s.missing} Chispas</span>
                      <span className="tabular-nums">
                        {data.xp}/{s.chispas}
                      </span>
                    </div>
                    <div className="mt-1 h-1.5 rounded-full bg-line/70">
                      <BarFill value={data.xp / s.chispas} className="bg-accent" />
                    </div>
                  </div>
                )}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>,
    document.body,
  );
}
