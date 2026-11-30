import { useEffect, useState } from "react";

import { Button } from "../ui";

interface Card {
  id: string;
  text: string;
  pair: string;
}

/** Pares de memória: vire duas cartas; se combinam, ficam abertas. */
export function MemoryGame({ pub, onFinish }: { pub: { cards: Card[]; pairs: number }; onFinish: (s: Record<string, unknown>) => void }) {
  const [open, setOpen] = useState<string[]>([]);
  const [matched, setMatched] = useState<string[]>([]);
  const [flips, setFlips] = useState(0);

  useEffect(() => {
    if (open.length !== 2) return;
    const [a, b] = open.map((id) => pub.cards.find((c) => c.id === id)!);
    if (a.pair === b.pair) {
      setMatched((m) => [...m, a.pair]);
      setOpen([]);
      return;
    }
    const t = setTimeout(() => setOpen([]), 900);
    return () => clearTimeout(t);
  }, [open, pub.cards]);

  useEffect(() => {
    if (matched.length === pub.pairs) {
      const t = setTimeout(() => onFinish({ matched, flips }), 500);
      return () => clearTimeout(t);
    }
  }, [matched, flips, pub.pairs, onFinish]);

  const flip = (card: Card) => {
    if (open.length === 2 || open.includes(card.id) || matched.includes(card.pair)) return;
    setFlips((f) => f + 1);
    setOpen((o) => [...o, card.id]);
  };

  return (
    <div className="space-y-3">
      <div className="flex justify-between text-sm text-slate-600">
        <span>
          Pares: {matched.length}/{pub.pairs}
        </span>
        <span>Viradas: {flips}</span>
      </div>
      <div className="grid grid-cols-3 gap-2 sm:grid-cols-4">
        {pub.cards.map((c) => {
          const visible = open.includes(c.id) || matched.includes(c.pair);
          const done = matched.includes(c.pair);
          return (
            <button
              key={c.id}
              onClick={() => flip(c)}
              aria-label={visible ? c.text : "carta virada para baixo"}
              className={`flex min-h-[84px] items-center justify-center rounded-xl border-2 p-2 text-center text-sm font-semibold transition ${
                done
                  ? "border-green-300 bg-green-50 text-green-900"
                  : visible
                    ? "animate-pop border-primary bg-surface text-slate-900"
                    : "border-primary-strong bg-primary text-white"
              }`}
            >
              {visible ? c.text : "?"}
            </button>
          );
        })}
      </div>
      <Button variant="ghost" onClick={() => onFinish({ matched, flips })}>
        Terminar agora
      </Button>
    </div>
  );
}
