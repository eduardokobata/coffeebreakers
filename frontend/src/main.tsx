import React from "react";
import ReactDOM from "react-dom/client";

import "@fontsource-variable/figtree";
import "@fontsource-variable/gabarito";

import App from "./App";
import "./index.css";

// Pede as fontes logo na abertura: nas áreas logadas os títulos só aparecem depois do
// carregamento do perfil, e sem isso a fonte dos títulos chegaria tarde (troca visível).
document.fonts?.load('600 1em "Gabarito Variable"').catch(() => undefined);
document.fonts?.load('400 1em "Figtree Variable"').catch(() => undefined);

// Rede de segurança do movimento: o conteúdo nunca depende da animação para aparecer.
// Se o navegador não avançar as animações (aba em segundo plano, captura automática),
// cada entrada é concluída 1,5 s depois de montada.
const ANIMATED = ".m-rise, .m-page, .m-drop, .m-draw, .m-bar, .m-indicator";
const settleLater = (el: Element) =>
  window.setTimeout(() => {
    // Só as animações do próprio elemento e dos seus ::before/::after (nunca as dos filhos,
    // para não encerrar a mecânica dos jogos).
    el.getAnimations?.({ subtree: true })
      .filter((a) => (a.effect as KeyframeEffect | null)?.target === el)
      .forEach((a) => {
        if (a.playState !== "finished") a.finish();
      });
  }, 1500);
new MutationObserver((mutations) => {
  for (const m of mutations) {
    if (m.type === "attributes" && m.target instanceof Element && m.target.matches(ANIMATED)) settleLater(m.target);
    m.addedNodes.forEach((n) => {
      if (!(n instanceof Element)) return;
      if (n.matches(ANIMATED)) settleLater(n);
      n.querySelectorAll(ANIMATED).forEach(settleLater);
    });
  }
}).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["class"] });

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
