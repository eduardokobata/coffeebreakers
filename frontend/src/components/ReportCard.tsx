import { useState } from "react";

import { api, ApiError, download } from "../api";
import { useApi } from "../hooks";
import type { ReportData } from "../types";
import { Button, Card, ErrorBox, Spinner } from "./ui";

const TITLE: Record<string, string> = {
  aluno: "Seu resumo",
  responsavel: "Relatório de hoje",
  professor: "Relatório para o professor",
};

/** Relatório do dia na visão do público de quem está logado (o servidor decide a visão pelo papel). */
export function ReportCard({ studentId, compact = false }: { studentId: string; compact?: boolean }) {
  const { data, error, loading, setData } = useApi<ReportData>(`/api/relatorios/${studentId}`);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  if (loading) return <Spinner label="Montando o relatório…" />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Relatório indisponível"} />;

  const act = async (fn: () => Promise<void>) => {
    setBusy(true);
    setErr(null);
    try {
      await fn();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card tone={compact ? "cobalt" : "plain"} className={compact ? "p-5 sm:p-6" : ""}>
      <div className="flex items-baseline justify-between gap-2">
        <h2 className="font-semibold text-ink">{TITLE[data.audience]}</h2>
        <span className="text-xs text-ink-muted">{new Date(data.day + "T12:00").toLocaleDateString("pt-BR")}</span>
      </div>
      <p className="mt-2 whitespace-pre-line leading-relaxed text-ink">{data.text}</p>
      {!compact && (
        <>
          <p className="mt-2 text-[0.6875rem] text-ink-muted">
            {data.generator_label}. O texto usa apenas os dados registrados no app.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button
              variant="secondary"
              disabled={busy}
              onClick={() => act(async () => setData(await api<ReportData>(`/api/relatorios/${studentId}/gerar`, { method: "POST" })))}
            >
              Atualizar
            </Button>
            <Button
              variant="secondary"
              disabled={busy}
              onClick={() => act(() => download(`/api/relatorios/${studentId}/pdf`, "relatorio.pdf"))}
            >
              Baixar PDF
            </Button>
          </div>
          <p className="mt-2 text-[0.6875rem] text-ink-muted">
            O PDF leva dados da criança para fora do app: compartilhe só com quem cuida dela.
          </p>
        </>
      )}
      {err && <ErrorBox message={err} />}
    </Card>
  );
}
