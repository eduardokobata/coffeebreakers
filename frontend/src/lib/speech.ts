/**
 * Narração com a voz do navegador (Web Speech API), ajustada para soar melhor:
 *
 * - escolhe a melhor voz pt-BR instalada (neurais/online/"premium" primeiro,
 *   eSpeak e vozes "novidade" por último) em vez da voz padrão do sistema;
 * - limpa o texto (marcação, emojis, setas, links) para a voz não soletrar símbolos
 *   e põe pontuação no fim de cada linha para ela pausar entre itens;
 * - fala em trechos curtos (por frase), o que evita o corte que o Chrome faz em
 *   falas longas (~15 s) e mantém a entonação natural de cada frase.
 */

const MAX_CHUNK = 180; // caracteres por fala; ~10 s em ritmo normal

export const speechSupported = () => typeof window !== "undefined" && "speechSynthesis" in window;

// --- escolha da voz ------------------------------------------------------------------

let voices: SpeechSynthesisVoice[] = [];

function refreshVoices() {
  voices = window.speechSynthesis.getVoices();
}

/** Carrega a lista de vozes cedo: no Chrome ela chega assíncrona (evento voiceschanged). */
export function preloadVoices() {
  if (!speechSupported() || voices.length) return;
  refreshVoices();
  window.speechSynthesis.addEventListener?.("voiceschanged", refreshVoices);
}

function voiceScore(v: SpeechSynthesisVoice): number {
  const lang = v.lang.toLowerCase().replace("_", "-");
  if (!lang.startsWith("pt")) return -Infinity;
  const name = v.name.toLowerCase();
  let s = lang === "pt-br" ? 100 : 0; // pt-PT só se não houver pt-BR
  if (/natural|neural|online/.test(name)) s += 60; // Edge: "Microsoft Francisca Online (Natural)"
  if (/premium/.test(name)) s += 55; // macOS/iOS: vozes baixadas em qualidade máxima
  if (/enhanced|aprimorad|melhorad/.test(name)) s += 45;
  if (/google/.test(name)) s += 40; // Chrome: "Google português do Brasil"
  if (/luciana|francisca|thalita|felipe|fernanda|antonio/.test(name)) s += 10;
  if (/espeak|compact/.test(name)) s -= 80; // robóticas
  if (/eddy|flo|grandma|grandpa|reed|rocko|sandy|shelley/.test(name)) s -= 60; // vozes "novidade" da Apple
  return s;
}

export function bestVoice(): SpeechSynthesisVoice | null {
  if (!speechSupported()) return null;
  if (!voices.length) refreshVoices();
  let best: SpeechSynthesisVoice | null = null;
  let bestScore = -Infinity;
  for (const v of voices) {
    const s = voiceScore(v);
    if (s > bestScore) {
      best = v;
      bestScore = s;
    }
  }
  return best;
}

// --- preparo do texto ----------------------------------------------------------------

/** Tira o que a voz leria errado ou em voz alta ("asterisco", "cerquilha", emojis…). */
export function cleanForSpeech(text: string): string {
  return text
    .replace(/```[\s\S]*?```/g, " ")
    .replace(/`([^`]*)`/g, "$1")
    .replace(/!\[[^\]]*\]\([^)]*\)/g, " ")
    .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
    .replace(/https?:\/\/\S+/g, " ")
    .replace(/(\*\*|__)(.+?)\1/g, "$2")
    .replace(/(^|[\s(])[*_]([^*_\n]+)[*_](?=[\s).,;:!?]|$)/gm, "$1$2")
    .replace(/^\s{0,3}#{1,6}\s*/gm, "")
    .replace(/^\s*(?:[-*•▪◦·]|\d+[.)])\s+/gm, "")
    .replace(/\p{Extended_Pictographic}️?/gu, "")
    .replace(/\s*[→⇒➜]\s*/g, ", ")
    .replace(/[*#|]/g, " ")
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    // linha sem pontuação final (título, item de lista) ganha ponto para a voz pausar
    .map((line) => (/[.!?…:;,]$/.test(line) ? line : `${line}.`))
    .join(" ")
    .replace(/\s+/g, " ")
    .replace(/\s+([.,;:!?…])/g, "$1")
    .trim();
}

function splitBy(text: string, sep: RegExp): string[] {
  return text.replace(sep, "$1\u0000").split("\u0000").map((s) => s.trim()).filter(Boolean);
}

/** Frase longa demais: quebra nas vírgulas e, em último caso, entre palavras. */
function shortPieces(sentence: string, max: number): string[] {
  if (sentence.length <= max) return [sentence];
  const out: string[] = [];
  for (const part of splitBy(sentence, /([,;:])\s+/g)) {
    if (part.length <= max) {
      out.push(part);
      continue;
    }
    let cur = "";
    for (const word of part.split(" ")) {
      if (cur && cur.length + 1 + word.length > max) {
        out.push(cur);
        cur = word;
      } else cur = cur ? `${cur} ${word}` : word;
    }
    if (cur) out.push(cur);
  }
  return out;
}

/** Divide em trechos de até `max` caracteres, sempre em fim de frase quando possível. */
export function splitForSpeech(text: string, max = MAX_CHUNK): string[] {
  const out: string[] = [];
  let cur = "";
  for (const sentence of splitBy(text, /([.!?…])\s+/g)) {
    for (const piece of shortPieces(sentence, max)) {
      if (cur && cur.length + 1 + piece.length > max) {
        out.push(cur);
        cur = piece;
      } else cur = cur ? `${cur} ${piece}` : piece;
    }
  }
  if (cur) out.push(cur);
  return out;
}

// --- reprodução ----------------------------------------------------------------------

let session = 0;
let onStopCurrent: (() => void) | null = null;
// O Chrome pode descartar a fala se o objeto for coletado pelo GC antes do fim.
let currentUtterance: SpeechSynthesisUtterance | null = null;

/** Interrompe a narração em andamento (de qualquer botão). */
export function stopSpeaking() {
  session++;
  if (currentUtterance) currentUtterance.onend = currentUtterance.onerror = null;
  currentUtterance = null;
  if (speechSupported()) window.speechSynthesis.cancel();
  const cb = onStopCurrent;
  onStopCurrent = null;
  cb?.();
}

/**
 * Lê `text` em voz alta. `onDone` é chamado quando termina ou quando é interrompida
 * (inclusive por outro botão começar a falar). Deve ser chamada dentro do clique:
 * o Safari do iOS só libera a fala a partir de um gesto do usuário.
 */
export function speak(text: string, onDone: () => void) {
  if (!speechSupported()) return;
  stopSpeaking();
  const id = session;
  onStopCurrent = onDone;
  const synth = window.speechSynthesis;
  const chunks = splitForSpeech(cleanForSpeech(text));
  const voice = bestVoice();
  let i = 0;

  const next = () => {
    if (id !== session) return; // foi cancelada ou substituída
    if (i >= chunks.length) {
      currentUtterance = null;
      onStopCurrent = null;
      onDone();
      return;
    }
    const u = new SpeechSynthesisUtterance(chunks[i++]);
    if (voice) u.voice = voice;
    u.lang = voice?.lang ?? "pt-BR";
    u.rate = 1;
    u.pitch = 1;
    u.onend = next;
    u.onerror = next; // pula o trecho problemático em vez de travar
    currentUtterance = u;
    synth.speak(u);
  };

  if (synth.paused) synth.resume(); // o Chrome às vezes fica "pausado" após trocar de aba
  next();
}
