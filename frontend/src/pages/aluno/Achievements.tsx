import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { useAuth } from "../../auth";
import { AvatarPicker } from "../../components/AvatarPicker";
import { avatarName, ChispaIcon, Chispas, MarcoAvatar, parseAvatar, SKIN_INFO, type SkinId } from "../../components/Marco";
import { BarFill, Button, Card, ErrorBox, MasteryBar, Spinner } from "../../components/ui";
import { useApi } from "../../hooks";
import type { Achievements as AchievementsData } from "../../types";

type Badge = AchievementsData["badges"][number];

function BadgeItem({ b }: { b: Badge }) {
  return (
    <li className={`flex items-center gap-3 rounded-2xl p-3 ${b.earned ? "bg-accent-soft/60" : "bg-raised/60"}`}>
      <span className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-surface text-2xl ${b.earned ? "" : "opacity-60 grayscale"}`} aria-hidden>
        {b.icon}
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex justify-between gap-2 text-sm">
          <span className="font-medium text-ink">{b.title}</span>
          <span className="shrink-0 text-xs tabular-nums text-ink-muted">{b.earned ? "✓ conquistada" : `${b.value}/${b.goal}`}</span>
        </div>
        <div className="text-xs text-ink-muted">{b.description}</div>
        {!b.earned && (
          <div className="mt-1.5">
            <MasteryBar value={b.value / b.goal} thresholds={false} height={4} />
          </div>
        )}
      </div>
    </li>
  );
}

export default function Achievements() {
  const { me } = useAuth();
  const [params, setParams] = useSearchParams();
  const { data, error, loading, setData } = useApi<AchievementsData>(`/api/alunos/${me!.user.id}/conquistas`);
  const [picking, setPicking] = useState(params.get("foto") === "1");
  useEffect(() => {
    if (params.get("foto") === "1") setPicking(true); // "Foto de perfil" no menu da conta
  }, [params]);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message="Não foi possível carregar suas conquistas." />;

  const { skin, variant } = parseAvatar(data.avatar);
  const lvl = data.level;
  const nextSkin = data.skins.find((s) => !s.unlocked && s.id in SKIN_INFO);
  const unlockedCount = data.skins.filter((s) => s.unlocked).length;
  const earned = data.badges.filter((b) => b.earned);
  const almost = data.badges.filter((b) => !b.earned).sort((a, b) => b.value / b.goal - a.value / a.goal);
  const close = () => {
    setPicking(false);
    if (params.get("foto")) {
      params.delete("foto");
      setParams(params, { replace: true });
    }
  };

  return (
    <div className="space-y-5">
      <Card className="m-rise p-5 sm:p-7">
        <div className="flex flex-col items-center gap-5 text-center sm:flex-row sm:text-left">
          <button
            type="button"
            onClick={() => setPicking(true)}
            className="group relative rounded-full focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-primary/30"
            aria-label="Trocar foto de perfil"
          >
            <MarcoAvatar skin={skin} variant={variant} size={120} title={avatarName(skin, variant)} />
            <span
              aria-hidden
              className="absolute -bottom-1 -right-1 grid h-9 w-9 place-items-center rounded-full border-4 border-surface bg-accent text-accent-on transition-transform group-hover:scale-105"
            >
              <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round">
                <path d="m14.5 5.5 4 4M4 20l1-4.5L16 4.5a1.4 1.4 0 0 1 2 0l1.5 1.5a1.4 1.4 0 0 1 0 2L8.5 19z" />
              </svg>
            </span>
          </button>
          <div className="min-w-0 flex-1">
            <p className="text-sm text-ink-muted">{avatarName(skin, variant)}</p>
            <h1 className="text-3xl font-semibold text-ink">Nível {lvl.level}</h1>
            <div className="mt-3 h-2.5 rounded-full bg-raised">
              <BarFill value={lvl.xp_in_level / (lvl.xp_in_level + lvl.xp_to_next)} className="bg-accent" />
            </div>
            <p className="mt-2 flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-sm text-ink-muted sm:justify-start">
              <Chispas value={data.xp} countFrom={0} className="font-semibold text-ink" />
              <span>faltam {lvl.xp_to_next} Chispas para o nível {lvl.level + 1}</span>
              <span>
                🔥 {data.streak} {data.streak === 1 ? "dia seguido" : "dias seguidos"}
              </span>
            </p>
          </div>
          <Button variant="secondary" onClick={() => setPicking(true)} className="shrink-0">
            Trocar foto de perfil
          </Button>
        </div>
        <p className="mt-5 rounded-2xl bg-raised px-4 py-3 text-sm text-ink-muted">
          <strong className="text-ink">Chispas animam a jornada:</strong> sobem seu nível e liberam skins do Marcobô. Elas não
          mudam o seu domínio das habilidades, que só cresce quando você acerta questões.
        </p>
      </Card>

      {nextSkin && (
        <Card tone="warm" className="m-rise relative overflow-hidden p-5 pl-6" >
          <span aria-hidden className="absolute inset-y-0 left-0 w-1.5 bg-accent" />
          <div className="flex flex-wrap items-center gap-4">
            <MarcoAvatar skin={nextSkin.id as SkinId} variant={variant} size={64} locked />
            <div className="min-w-0 flex-1">
              <p className="text-sm font-medium text-accent-ink">Próxima skin</p>
              <h2 className="text-lg font-semibold text-ink">{SKIN_INFO[nextSkin.id as SkinId].name}</h2>
              <p className="text-sm text-ink-muted">
                Faltam {nextSkin.missing} Chispas. A única forma de ganhar mais skins é fazendo as tarefas e ganhando mais
                Chispas.
              </p>
            </div>
            <span className="text-sm font-semibold tabular-nums text-ink">
              {unlockedCount} de {data.skins.length} skins
            </span>
          </div>
        </Card>
      )}

      {almost.length > 0 && (
        <Card className="m-rise p-5 sm:p-6">
          <h2 className="section-mark text-lg font-semibold text-ink">Quase lá</h2>
          <p className="mb-4 mt-1 text-sm text-ink-muted">As que estão mais perto aparecem primeiro.</p>
          <ul className="m-stagger grid gap-3 sm:grid-cols-2">
            {almost.map((b) => (
              <BadgeItem key={b.id} b={b} />
            ))}
          </ul>
        </Card>
      )}

      <Card className="m-rise p-5 sm:p-6">
        <div className="mb-4 flex items-baseline justify-between gap-3">
          <h2 className="section-mark text-lg font-semibold text-ink">Conquistadas</h2>
          <span className="text-sm font-semibold tabular-nums text-ink-muted">
            {earned.length} de {data.badges.length}
          </span>
        </div>
        {earned.length ? (
          <ul className="m-stagger grid gap-3 sm:grid-cols-2">
            {earned.map((b) => (
              <BadgeItem key={b.id} b={b} />
            ))}
          </ul>
        ) : (
          <p className="text-sm text-ink-muted">A primeira vem logo na primeira questão respondida.</p>
        )}
      </Card>

      <p className="flex items-center justify-center gap-1.5 text-xs text-ink-muted">
        <ChispaIcon size={14} /> Chispas vêm de questões, tarefas de casa, minijogos e habilidades concluídas.
      </p>

      {picking && <AvatarPicker data={data} onClose={close} onSaved={setData} />}
    </div>
  );
}
