import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

/**
 * Preferências de leitura e movimento deste aparelho (Configurações > Acessibilidade).
 * Viram atributos no <html> que o CSS lê (src/index.css): data-font, data-spacing,
 * data-contrast e data-motion. O tema (claro/escuro/sistema) fica em theme.tsx.
 * O script do index.html aplica os mesmos atributos antes da primeira pintura.
 */
export const PREFS_KEY = "marco-acessibilidade";

export type FontScale = "normal" | "grande" | "maior";

export interface Preferences {
  fontScale: FontScale;
  readingSpacing: boolean;
  highContrast: boolean;
  reduceMotion: boolean;
}

export const DEFAULT_PREFERENCES: Preferences = {
  fontScale: "normal",
  readingSpacing: false,
  highContrast: false,
  reduceMotion: false,
};

function read(): Preferences {
  try {
    const raw = JSON.parse(localStorage.getItem(PREFS_KEY) ?? "{}");
    return {
      fontScale: ["normal", "grande", "maior"].includes(raw.fontScale) ? raw.fontScale : "normal",
      readingSpacing: raw.readingSpacing === true,
      highContrast: raw.highContrast === true,
      reduceMotion: raw.reduceMotion === true,
    };
  } catch {
    return DEFAULT_PREFERENCES;
  }
}

export function applyPreferences(p: Preferences) {
  const root = document.documentElement;
  const set = (name: string, value: string | null) => {
    if (value) root.setAttribute(name, value);
    else root.removeAttribute(name);
  };
  set("data-font", p.fontScale === "normal" ? null : p.fontScale);
  set("data-spacing", p.readingSpacing ? "amplo" : null);
  set("data-contrast", p.highContrast ? "alto" : null);
  set("data-motion", p.reduceMotion ? "reduzido" : null);
}

interface PreferencesValue {
  prefs: Preferences;
  update: (patch: Partial<Preferences>) => void;
  reset: () => void;
  /** O sistema operacional já pede menos movimento (independe da escolha no app). */
  systemReducesMotion: boolean;
}

const PreferencesContext = createContext<PreferencesValue | null>(null);

export function PreferencesProvider({ children }: { children: ReactNode }) {
  const [prefs, setPrefs] = useState<Preferences>(read);
  const [systemReducesMotion, setSystemReducesMotion] = useState(
    () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false,
  );

  useEffect(() => {
    applyPreferences(prefs);
    try {
      localStorage.setItem(PREFS_KEY, JSON.stringify(prefs));
    } catch {
      /* armazenamento indisponível: vale só nesta aba */
    }
  }, [prefs]);

  useEffect(() => {
    const media = window.matchMedia?.("(prefers-reduced-motion: reduce)");
    if (!media) return;
    const onChange = () => setSystemReducesMotion(media.matches);
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, []);

  const update = useCallback((patch: Partial<Preferences>) => setPrefs((p) => ({ ...p, ...patch })), []);
  const reset = useCallback(() => setPrefs(DEFAULT_PREFERENCES), []);

  return (
    <PreferencesContext.Provider value={{ prefs, update, reset, systemReducesMotion }}>{children}</PreferencesContext.Provider>
  );
}

export function usePreferences(): PreferencesValue {
  const ctx = useContext(PreferencesContext);
  if (!ctx) throw new Error("usePreferences fora do PreferencesProvider");
  return ctx;
}

/** Movimento reduzido agora: escolha no app (data-motion) ou preferência do sistema. Para animações feitas em JS. */
export function motionReduced(): boolean {
  if (typeof document === "undefined") return true;
  return (
    document.documentElement.getAttribute("data-motion") === "reduzido" ||
    (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false)
  );
}
