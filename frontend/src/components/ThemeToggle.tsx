import { useTheme } from "../theme";
import { IconMoon, IconSun } from "./icons";

/** Alterna claro/escuro. O nome acessível diz para qual tema o botão leva. */
export function ThemeToggle({ className = "" }: { className?: string }) {
  const { theme, toggle } = useTheme();
  const dark = theme === "dark";
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={dark ? "Usar tema claro" : "Usar tema escuro"}
      title={dark ? "Tema claro" : "Tema escuro"}
      className={`inline-flex h-10 w-10 items-center justify-center rounded-xl text-ink-muted transition hover:bg-raised hover:text-ink active:scale-95 motion-reduce:transition-none ${className}`}
    >
      {dark ? <IconSun /> : <IconMoon />}
    </button>
  );
}
