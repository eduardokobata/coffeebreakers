import { useCallback, useEffect, useRef, useState } from "react";

import { api, ApiError } from "./api";
import { motionReduced } from "./preferences";

export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(Boolean(path));

  const reload = useCallback(async () => {
    if (!path) return;
    setLoading(true);
    try {
      setData(await api<T>(path));
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e : new ApiError(0, "erro", String(e)));
    } finally {
      setLoading(false);
    }
  }, [path]);

  useEffect(() => {
    reload();
  }, [reload]);

  return { data, error, loading, reload, setData };
}

export function pct(x: number): string {
  return `${Math.round(x * 100)}%`;
}

export const DISCIPLINES: { id: string; title: string }[] = [
  { id: "matematica", title: "Matemática" },
  { id: "lingua_portuguesa", title: "Língua Portuguesa" },
];

/**
 * Número que conta até o valor novo (Chispas, por exemplo) em ~700ms, com desaceleração.
 * Começa em `from` (padrão: o próprio valor, sem animar na montagem). Sob movimento reduzido, troca na hora.
 */
export function useCountUp(value: number, from: number = value, duration = 700): number {
  const [shown, setShown] = useState(from);
  const current = useRef(from);
  useEffect(() => {
    const start = current.current;
    if (start === value || motionReduced()) {
      current.current = value;
      setShown(value);
      return;
    }
    let frame = 0;
    const t0 = performance.now();
    const step = (t: number) => {
      const k = Math.min(1, (t - t0) / duration);
      const eased = 1 - Math.pow(1 - k, 3);
      const next = Math.round(start + (value - start) * eased);
      current.current = next;
      setShown(next);
      if (k < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [value, duration]);
  return shown;
}
