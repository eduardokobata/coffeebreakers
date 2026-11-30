import { useEffect, useState } from "react";

import { api } from "../api";
import type { Limits } from "../types";
import { Button } from "./ui";

const DISMISS_KEY = "trilha-pausa-dispensada";

/**
 * Gancho de limites de uso (ECA Digital): lembrete de pausa e teto diário.
 * Desligado por padrão; só aparece se o servidor tiver limites configurados.
 */
export function LimitsWatcher() {
  const [limits, setLimits] = useState<Limits | null>(null);
  const [dismissedAt, setDismissedAt] = useState<number>(() => {
    try {
      return Number(sessionStorage.getItem(DISMISS_KEY) ?? 0);
    } catch {
      return 0;
    }
  });

  useEffect(() => {
    let alive = true;
    const check = () =>
      api<Limits>("/api/estudo/limites")
        .then((l) => alive && setLimits(l))
        .catch(() => undefined);
    check();
    const t = setInterval(check, 60_000);
    return () => {
      alive = false;
      clearInterval(t);
    };
  }, []);

  if (!limits?.enabled) return null;
  const recentlyDismissed = Date.now() - dismissedAt < limits.break_every_min * 60_000;
  if (limits.cap_reached)
    return (
      <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900" role="status">
        ⏸️ Você já estudou {limits.daily_cap_min} minutos hoje. O app vai te esperar amanhã!
      </div>
    );
  if (!limits.break_due || recentlyDismissed) return null;
  return (
    <div className="fixed inset-0 z-20 flex items-center justify-center bg-slate-900/40 p-4" role="dialog" aria-modal>
      <div className="max-w-sm rounded-2xl bg-surface p-5 text-center shadow-xl">
        <div className="text-4xl" aria-hidden>
          🧃
        </div>
        <h2 className="mt-2 text-lg font-bold">Hora de uma pausa</h2>
        <p className="mt-1 text-sm text-slate-600">
          Você está estudando há um tempinho. Levante, beba água e descanse os olhos uns minutos.
        </p>
        <Button
          className="mt-4"
          onClick={() => {
            const now = Date.now();
            setDismissedAt(now);
            try {
              sessionStorage.setItem(DISMISS_KEY, String(now));
            } catch {
              /* sem armazenamento: o lembrete volta no próximo ciclo */
            }
          }}
        >
          Ok, já volto
        </Button>
      </div>
    </div>
  );
}
