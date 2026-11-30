import { useId, type ReactNode } from "react";

import { useCountUp } from "../hooks";

/*
 * O Marcobô, personagem do Marco: um robozinho curioso (não humano) com as cores da marca. Cabeça cobalto, visor
 * escuro com olhos de luz, parafusos laranja e uma antena que termina no marcador laranja da
 * logo. Cada skin troca roupa e acessórios e tem dois desenhos: "p" e "f" (este com cílios,
 * bochechas, cabeça mais arredondada e um laço). A interface não rotula os desenhos: o aluno
 * escolhe olhando a figura.
 * Valor salvo no backend: "<skin>-<p|f>" (app/domain/gamification.py, SKINS).
 */

export type SkinId = "classico" | "explorador" | "cientista" | "astronauta" | "karateca" | "gamer" | "detetive" | "musico";
export type Variant = "p" | "f";

export const SKIN_INFO: Record<SkinId, { name: string; tagline: string }> = {
  classico: { name: "Marcobô Clássico", tagline: "O Marcobô de sempre: antena ligada e muita vontade de aprender com você." },
  explorador: { name: "Marcobô Explorador", tagline: "Não sai sem o chapéu. Jura que toda trilha esconde um atalho." },
  cientista: { name: "Marcobô Cientista", tagline: "Faz experiências com frações. Até hoje, nenhuma explodiu." },
  astronauta: { name: "Marcobô Astronauta", tagline: "Contou as estrelas até a Lua. Perdeu a conta no 3/4." },
  karateca: { name: "Marcobô Karateca", tagline: "Faixa na cabeça e golpe certeiro em equação do 1º grau." },
  gamer: { name: "Marcobô Gamer", tagline: "Joga com uma mão e anota a resposta com a outra." },
  detetive: { name: "Marcobô Detetive", tagline: "Segue as pistas até a base que faltou. Caso resolvido." },
  musico: { name: "Marcobô Músico", tagline: "Acha que fração é ritmo: meia nota aqui, um quarto ali." },
};

export function parseAvatar(value: string | null | undefined): { skin: SkinId; variant: Variant } {
  const [skin, variant] = (value ?? "").split("-");
  return skin in SKIN_INFO && (variant === "p" || variant === "f")
    ? { skin: skin as SkinId, variant }
    : { skin: "classico", variant: "p" };
}

/** Nome da skin. Os dois desenhos de uma skin têm o mesmo nome (sem rótulo de versão). */
export function avatarName(skin: SkinId, _variant?: Variant): string {
  return SKIN_INFO[skin].name;
}

const C = {
  cobalt: "#2563EB",
  cobaltDark: "#1E40AF",
  orange: "#F97316",
  visor: "#0E1A3A",
  light: "#E0F2FE",
  ink: "#0F172A",
  white: "#F8FAFC",
  cheek: "#FB7185",
};

/** Fundo do círculo da foto por skin. */
const BG: Record<SkinId, string> = {
  classico: "#DBEAFE",
  explorador: "#DCFCE7",
  cientista: "#E0F2FE",
  astronauta: "#0F172A",
  karateca: "#FFEDD5",
  gamer: "#CCFBF1",
  detetive: "#FEF3C7",
  musico: "#FFE4E6",
};

function Bow({ x, y, color = C.cheek, scale = 1 }: { x: number; y: number; color?: string; scale?: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${scale})`}>
      <path d="M0 0 L-9 -6 L-9 6 Z M0 0 L9 -6 L9 6 Z" fill={color} stroke={C.ink} strokeWidth="1.2" strokeLinejoin="round" />
      <circle r="2.8" fill={color} stroke={C.ink} strokeWidth="1.2" />
    </g>
  );
}

function Antenna({ top = 8 }: { top?: number }) {
  return (
    <g>
      <line x1="60" y1="30" x2="60" y2={top + 10} stroke={C.cobaltDark} strokeWidth="3" strokeLinecap="round" />
      <path d={`M60 ${top}h10v12l-5-3-5 3z`} fill={C.orange} />
    </g>
  );
}

function Body({ color, children }: { color: string; children?: ReactNode }) {
  return (
    <g>
      <rect x="27" y="86" width="12" height="22" rx="6" fill={color} />
      <rect x="81" y="86" width="12" height="22" rx="6" fill={color} />
      <rect x="54" y="74" width="12" height="9" fill={C.cobaltDark} />
      <rect x="36" y="80" width="48" height="40" rx="15" fill={color} />
      {children}
    </g>
  );
}

function Head({ f }: { f: boolean }) {
  return (
    <g>
      <circle cx="30" cy="54" r="5" fill={C.orange} />
      <circle cx="90" cy="54" r="5" fill={C.orange} />
      <rect x="30" y="30" width="60" height="48" rx={f ? 24 : 17} fill={C.cobalt} />
      <rect x="38" y="40" width="44" height="28" rx={f ? 13 : 10} fill={C.visor} />
      {/* olhos: piscam uma vez quando o Marcobô está num botão ou link sob o mouse (index.css) */}
      <g className="m-avatar-eyes">
        <ellipse cx="51" cy="53" rx="4.5" ry="6" fill={C.light} />
        <ellipse cx="69" cy="53" rx="4.5" ry="6" fill={C.light} />
        <circle cx="52.3" cy="51" r="1.4" fill={C.visor} />
        <circle cx="70.3" cy="51" r="1.4" fill={C.visor} />
      </g>
      <path d="M52 61.5 Q60 67.5 68 61.5" fill="none" stroke={C.light} strokeWidth="2.5" strokeLinecap="round" />
      {f && (
        <g stroke={C.light} strokeWidth="1.6" strokeLinecap="round">
          {/* cílios */}
          <path d="M46.5 48.5l-2.6-2.4M49 46.8l-1.2-3M52.4 46.6l.4-3.1" />
          <path d="M73.5 48.5l2.6-2.4M71 46.8l1.2-3M67.6 46.6l-.4-3.1" />
        </g>
      )}
      {f && (
        <g fill={C.cheek} opacity="0.75">
          <circle cx="44.5" cy="62" r="2.6" />
          <circle cx="75.5" cy="62" r="2.6" />
        </g>
      )}
    </g>
  );
}

/** Roupa e acessórios de cada skin. "under" vai atrás da cabeça; "over", na frente. */
function skinParts(skin: SkinId, f: boolean): { body: ReactNode; under?: ReactNode; over?: ReactNode; antenna?: boolean } {
  switch (skin) {
    case "classico":
      return {
        body: (
          <Body color={C.cobaltDark}>
            <circle cx="60" cy="96" r="6" fill={C.orange} />
            <circle cx="60" cy="96" r="2.5" fill="#FFEDD5" />
          </Body>
        ),
        over: f ? <Bow x={41} y={31} color={C.orange} /> : null,
        antenna: true,
      };
    case "explorador":
      return {
        body: (
          <Body color="#A16207">
            <path d="M44 82l10 30M76 82l-10 30" stroke="#713F12" strokeWidth="3" />
            <circle cx="55" cy="96" r="4" fill={C.ink} />
            <circle cx="65" cy="96" r="4" fill={C.ink} />
            <rect x="57" y="94" width="6" height="3" fill={C.ink} />
          </Body>
        ),
        over: (
          <g>
            <ellipse cx="60" cy="32" rx="40" ry="7" fill="#CA8A04" />
            <path d="M40 31c0-12 9-19 20-19s20 7 20 19z" fill="#CA8A04" />
            <rect x="40" y="25" width="40" height="5" fill={C.orange} />
            {f && <Bow x={76} y={27} color={C.cheek} scale={0.85} />}
          </g>
        ),
      };
    case "cientista":
      return {
        body: (
          <Body color={C.white}>
            <path d="M60 80v40M48 80l12 16 12-16" fill="none" stroke="#94A3B8" strokeWidth="2" />
            <rect x="67" y="98" width="9" height="10" rx="2" fill="none" stroke="#94A3B8" strokeWidth="1.8" />
            <line x1="70" y1="94" x2="70" y2="101" stroke={C.cobalt} strokeWidth="2" />
            {/* frasco na mão */}
            <path d="M24 92h8l-2 4v6l5 8h-14l5-8v-6z" fill="#BBF7D0" stroke={C.ink} strokeWidth="1.3" strokeLinejoin="round" />
          </Body>
        ),
        over: (
          <g>
            <rect x="30" y="33" width="60" height="5" rx="2.5" fill={C.ink} />
            <circle cx="48" cy="35" r="7" fill="#7DD3FC" stroke={C.ink} strokeWidth="2.2" />
            <circle cx="72" cy="35" r="7" fill="#7DD3FC" stroke={C.ink} strokeWidth="2.2" />
            {f && <Bow x={88} y={40} color={C.cheek} scale={0.8} />}
          </g>
        ),
        antenna: true,
      };
    case "astronauta":
      return {
        under: (
          <g fill="#FDE68A">
            <circle cx="16" cy="22" r="1.6" />
            <circle cx="100" cy="16" r="1.4" />
            <circle cx="104" cy="70" r="1.2" />
            <circle cx="14" cy="76" r="1.2" />
          </g>
        ),
        body: (
          <Body color="#E2E8F0">
            <rect x="44" y="90" width="14" height="10" rx="2" fill={C.cobalt} />
            <rect x="62" y="90" width="14" height="4" rx="2" fill={C.orange} />
            <rect x="62" y="96" width="10" height="4" rx="2" fill={C.orange} />
          </Body>
        ),
        over: (
          <g>
            <circle cx="60" cy="53" r="35" fill="#BAE6FD" fillOpacity="0.18" stroke={C.white} strokeWidth="3" />
            <path d="M38 34a28 28 0 0 1 14-9" fill="none" stroke={C.white} strokeWidth="3" strokeLinecap="round" opacity="0.8" />
            {f && <Bow x={60} y={18} color={C.cheek} />}
          </g>
        ),
        antenna: true,
      };
    case "karateca":
      return {
        body: (
          <Body color={C.white}>
            <path d="M48 80l12 18 12-18" fill="none" stroke="#CBD5E1" strokeWidth="2.5" />
            <rect x="36" y="100" width="48" height="6" fill={C.ink} />
            <path d="M58 106l-4 9M62 106l4 9" stroke={C.ink} strokeWidth="3" strokeLinecap="round" />
          </Body>
        ),
        over: (
          <g>
            <rect x="30" y="35" width="60" height="6" fill={C.orange} />
            <path d={f ? "M90 37l10 10M90 39l6 13" : "M90 37l9 6M90 39l5 9"} stroke={C.orange} strokeWidth="4" strokeLinecap="round" />
            {f && <Bow x={90} y={38} color={C.cheek} scale={0.8} />}
          </g>
        ),
        antenna: true,
      };
    case "gamer":
      return {
        body: (
          <Body color={C.cobaltDark}>
            <path d="M44 82q16 10 32 0" fill="none" stroke="#1E3A8A" strokeWidth="3" />
            <rect x="44" y="94" width="32" height="14" rx="7" fill={C.ink} />
            <path d="M50 101h6M53 98v6" stroke={C.white} strokeWidth="1.8" strokeLinecap="round" />
            <circle cx="66" cy="100" r="1.8" fill={C.orange} />
            <circle cx="70" cy="103" r="1.8" fill="#22C55E" />
          </Body>
        ),
        over: (
          <g>
            <path d="M28 52a32 32 0 0 1 64 0" fill="none" stroke={C.ink} strokeWidth="5" strokeLinecap="round" />
            <rect x="22" y="46" width="12" height="18" rx="5" fill={C.orange} />
            <rect x="86" y="46" width="12" height="18" rx="5" fill={C.orange} />
            {f && <Bow x={60} y={21} color={C.cheek} />}
          </g>
        ),
      };
    case "detetive":
      return {
        body: (
          <Body color="#B45309">
            <path d="M48 80l12 14 12-14" fill="none" stroke="#78350F" strokeWidth="2.5" />
            <circle cx="60" cy="102" r="1.8" fill="#78350F" />
            <circle cx="60" cy="110" r="1.8" fill="#78350F" />
            {/* lupa */}
            <circle cx="96" cy="88" r="8" fill="#BAE6FD" fillOpacity="0.6" stroke={C.ink} strokeWidth="2.5" />
            <path d="M90 94l-6 7" stroke={C.ink} strokeWidth="3.5" strokeLinecap="round" />
          </Body>
        ),
        over: (
          <g>
            <path d="M34 33c0-14 12-21 26-21s26 7 26 21z" fill="#92400E" />
            <path d="M30 33h60" stroke="#78350F" strokeWidth="4" strokeLinecap="round" />
            <g fill="#78350F" opacity="0.7">
              <circle cx="48" cy="22" r="1.6" />
              <circle cx="60" cy="18" r="1.6" />
              <circle cx="72" cy="22" r="1.6" />
              <circle cx="54" cy="27" r="1.6" />
              <circle cx="66" cy="27" r="1.6" />
            </g>
            {f && <Bow x={44} y={28} color={C.cheek} scale={0.85} />}
          </g>
        ),
      };
    case "musico":
      return {
        under: (
          <g fill={C.cobalt}>
            <path d="M14 30v12a3 3 0 1 1-2-2.8V30z" />
            <path d="M102 24v12a3 3 0 1 1-2-2.8V24h6v3h-4z" />
          </g>
        ),
        body: (
          <Body color={C.cobalt}>
            <path d="M60 88l2.5 5 5.5.8-4 3.9 1 5.5-5-2.6-5 2.6 1-5.5-4-3.9 5.5-.8z" fill="#FDE68A" />
            {/* violão */}
            <ellipse cx="88" cy="104" rx="9" ry="11" fill={C.orange} stroke={C.ink} strokeWidth="1.3" />
            <circle cx="88" cy="104" r="3" fill={C.ink} />
            <rect x="86" y="72" width="4" height="22" rx="1.5" fill="#78350F" />
          </Body>
        ),
        over: f ? <Bow x={41} y={31} color={C.cheek} /> : null,
        antenna: true,
      };
  }
}

/** Foto de perfil do aluno: o Marcobô com a skin escolhida, num círculo. */
export function MarcoAvatar({
  skin = "classico",
  variant = "p",
  size = 48,
  locked = false,
  title,
  className = "",
}: {
  skin?: SkinId;
  variant?: Variant;
  size?: number;
  locked?: boolean;
  title?: string;
  className?: string;
}) {
  const clip = useId().replace(/:/g, "");
  const parts = skinParts(skin, variant === "f");
  return (
    <svg
      viewBox="0 0 120 120"
      width={size}
      height={size}
      role={title ? "img" : undefined}
      aria-label={title}
      aria-hidden={title ? undefined : true}
      className={`shrink-0 ${className}`}
    >
      <defs>
        <clipPath id={clip}>
          <circle cx="60" cy="60" r="60" />
        </clipPath>
      </defs>
      <g clipPath={`url(#${clip})`} style={locked ? { filter: "grayscale(1) brightness(0.55) contrast(0.9)" } : undefined}>
        <circle cx="60" cy="60" r="60" fill={BG[skin]} />
        {/* o boneco inteiro cresce um pouco a partir da base no hover (index.css, .m-avatar-head) */}
        <g className="m-avatar-head">
          {parts.under}
          {parts.antenna && <Antenna />}
          {parts.body}
          <Head f={variant === "f"} />
          {parts.over}
        </g>
      </g>
    </svg>
  );
}

/** Avatar a partir do valor salvo ("astronauta-f"). */
export function StudentAvatar({ value, size = 48, className = "" }: { value?: string | null; size?: number; className?: string }) {
  const { skin, variant } = parseAvatar(value);
  return <MarcoAvatar skin={skin} variant={variant} size={size} title={avatarName(skin, variant)} className={className} />;
}

/** A Chispa: faísca laranja que acompanha a pontuação do aluno. */
export function ChispaIcon({ size = 16, className = "" }: { size?: number; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} aria-hidden className={`shrink-0 ${className}`}>
      <path d="M12 1.5l2.3 7.2 7.2 2.3-7.2 2.3-2.3 7.2-2.3-7.2L2.5 11l7.2-2.3z" fill="#F97316" />
      <path d="M19 2l.8 2.2L22 5l-2.2.8L19 8l-.8-2.2L16 5l2.2-.8z" fill="#FDBA74" />
    </svg>
  );
}

/** "502 Chispas" / "1 Chispa", com a faísca. `countFrom`: conta a partir desse valor ao aparecer. */
export function Chispas({
  value,
  className = "",
  plus = false,
  countFrom,
}: {
  value: number;
  className?: string;
  plus?: boolean;
  countFrom?: number;
}) {
  const shown = useCountUp(value, countFrom ?? value);
  return (
    <span className={`inline-flex items-center gap-1 tabular-nums ${className}`}>
      <ChispaIcon size={14} />
      {plus ? "+" : ""}
      <span aria-hidden>{shown}</span>
      <span className="sr-only">{value}</span> {Math.abs(value) === 1 ? "Chispa" : "Chispas"}
    </span>
  );
}

/** Fotos de vários alunos sobrepostas, com "+N" quando passam do máximo. */
export function AvatarStack({
  people,
  max = 5,
  size = 28,
}: {
  people: { id: string; name: string; avatar?: string | null }[];
  max?: number;
  size?: number;
}) {
  const shown = people.slice(0, max);
  const rest = people.length - shown.length;
  return (
    <span className="inline-flex items-center" aria-label={people.map((p) => p.name).join(", ")} role="img">
      {shown.map((p, i) => (
        <span key={p.id} className="rounded-full ring-2 ring-surface" style={{ marginLeft: i ? -size / 3.2 : 0 }} title={p.name}>
          <StudentAvatar value={p.avatar} size={size} />
        </span>
      ))}
      {rest > 0 && (
        <span
          className="grid place-items-center rounded-full bg-raised text-[0.6875rem] font-semibold tabular-nums text-ink-muted ring-2 ring-surface"
          style={{ width: size, height: size, marginLeft: -size / 3.2 }}
        >
          +{rest}
        </span>
      )}
    </span>
  );
}
