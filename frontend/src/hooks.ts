import { useCallback, useEffect, useState } from "react";

import { api, ApiError } from "./api";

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
