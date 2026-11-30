/** @type {import('tailwindcss').Config} */

/* Toda cor vem de variáveis CSS (src/index.css e src/palette.css), em canais RGB para aceitar
   opacidade (bg-primary/10). O tema escuro só troca as variáveis em :root[data-theme="dark"]. */
const token = (name) => `rgb(var(--color-${name}) / <alpha-value>)`;
const SHADES = ["50", "100", "200", "300", "400", "500", "600", "700", "800", "900", "950"];
const scale = (hue) => Object.fromEntries(SHADES.map((s) => [s, `rgb(var(--pal-${hue}-${s}) / <alpha-value>)`]));

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: ["selector", '[data-theme="dark"]'],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: token("primary"), // preenchimentos (texto branco por cima)
          hover: token("primary-hover"),
          strong: token("primary-strong"), // títulos e texto de destaque
          ink: token("primary-ink"), // links e texto azul sobre a superfície
          soft: token("primary-soft"),
        },
        accent: {
          DEFAULT: token("accent"),
          strong: token("accent-strong"),
          ink: token("accent-ink"),
          soft: token("accent-soft"),
          on: token("on-accent"), // texto sobre o laranja
        },
        canvas: token("canvas"),
        surface: token("surface"),
        raised: token("raised"),
        line: token("line"),
        ink: { DEFAULT: token("ink"), muted: token("ink-muted") },
        slate: scale("slate"),
        green: scale("green"),
        emerald: scale("emerald"),
        amber: scale("amber"),
        orange: scale("orange"),
        red: scale("red"),
        blue: scale("blue"),
        sky: scale("sky"),
        // Compatibilidade com o nome antigo.
        brand: { 50: token("primary-soft"), 500: token("primary"), 600: token("primary"), 700: token("primary-hover") },
      },
      fontFamily: {
        sans: ["var(--font-sans)"],
        display: ["var(--font-display)"],
      },
      boxShadow: {
        card: "var(--shadow-card)",
        lift: "var(--shadow-lift)",
      },
    },
  },
  plugins: [],
};
