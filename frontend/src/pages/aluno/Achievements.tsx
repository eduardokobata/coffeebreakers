import { useState } from "react";

import { api } from "../../api";
import { useAuth } from "../../auth";
import { Card, ErrorBox, MasteryBar, Spinner } from "../../components/ui";
import { useApi } from "../../hooks";
import type { Achievements as AchievementsData } from "../../types";

export default function Achievements() {
  const { me } = useAuth();
  const { data, error, loading, setData } = useApi<AchievementsData>(`/api/alunos/${me!.user.id}/conquistas`);
  const [saving, setSaving] = useState(false);
  if (loading) return <Spinner />;
  if (error || !data) return <ErrorBox message={error?.message ?? "Erro"} />;

  const choose = async (avatar: string) => {
    setSaving(true);
    try {
      setData(await api<AchievementsData>("/api/alunos/eu/avatar", { method: "PUT", body: { avatar } }));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <Card className="text-center">
        <div className="text-6xl" aria-label="seu avatar">
          {data.avatar}
        </div>
        <div className="mt-2 text-lg font-bold">Nível {data.level.level}</div>
        <div className="text-sm text-slate-600">
          {data.xp} XP · 🔥 {data.streak} {data.streak === 1 ? "dia seguido" : "dias seguidos"}
        </div>
      </Card>

      <Card>
        <h2 className="mb-2 font-semibold text-slate-900">Avatares</h2>
        <div className="grid grid-cols-4 gap-2 sm:grid-cols-7">
          {data.avatars.map((a) => (
            <button
              key={a.icon}
              disabled={!a.unlocked || saving}
              onClick={() => choose(a.icon)}
              title={a.unlocked ? "Usar este avatar" : `Desbloqueie com: ${a.requires}`}
              className={`flex aspect-square flex-col items-center justify-center rounded-xl border-2 text-3xl ${
                data.avatar === a.icon ? "border-[#2a78d6] bg-blue-50" : "border-slate-200 bg-white"
              } ${a.unlocked ? "" : "opacity-40 grayscale"}`}
            >
              <span aria-hidden>{a.icon}</span>
              {!a.unlocked && <span className="text-[10px] text-slate-600">🔒</span>}
            </button>
          ))}
        </div>
      </Card>

      <Card>
        <h2 className="mb-2 font-semibold text-slate-900">Conquistas</h2>
        <ul className="space-y-3">
          {data.badges.map((b) => (
            <li key={b.id} className={`flex items-center gap-3 ${b.earned ? "" : "opacity-70"}`}>
              <span className={`text-2xl ${b.earned ? "" : "grayscale"}`} aria-hidden>
                {b.icon}
              </span>
              <div className="min-w-0 flex-1">
                <div className="flex justify-between gap-2 text-sm">
                  <span className="font-medium text-slate-900">{b.title}</span>
                  <span className="shrink-0 text-xs text-slate-600">{b.earned ? "✓ conquistada" : `${b.value}/${b.goal}`}</span>
                </div>
                <div className="text-xs text-slate-500">{b.description}</div>
                {!b.earned && (
                  <div className="mt-1">
                    <MasteryBar value={b.value / b.goal} thresholds={false} height={4} />
                  </div>
                )}
              </div>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
