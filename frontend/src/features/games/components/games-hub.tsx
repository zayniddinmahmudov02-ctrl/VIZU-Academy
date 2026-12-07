"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Star, Swords, Trophy, Users } from "lucide-react";

import BattleIcon from "@/components/icons/battle-icon";
import { GlassPanel } from "@/features/battle/components/battle-ui";
import { getBattleSummary } from "@/features/battle/services/battle-service";
import { CrosswordIcon, ShashkaIcon } from "@/features/games/components/game-icons";
import { getHome as getCrosswordHome } from "@/features/games/crossword/services/crossword-service";
import { getMyStats } from "@/features/games/checkers/services/checkers-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

interface GameCard {
  id: string;
  href: string;
  icon: React.ReactNode;
  name: string;
  desc: string;
  difficulty: 1 | 2 | 3;
  difficultyKey: string;
  modes: string;
  players: string;
  best: string;
  rating: string;
}

/** "O‘YINLAR / SPIELE": every real game of the platform in one place. A game appears here only when it exists in the product (Battle, Shashka). */
export default function GamesHub() {
  const { t, language } = useTranslation();
  const battle = useQuery({ queryKey: ["battle-summary"], queryFn: getBattleSummary, staleTime: 30_000, retry: 1 });
  const shashka = useQuery({ queryKey: ["checkers-me"], queryFn: getMyStats, staleTime: 30_000, retry: 1 });

  const crossword = useQuery({ queryKey: ["crossword-home"], queryFn: getCrosswordHome, staleTime: 30_000, retry: 1 });

  const b = battle.data;
  const d = shashka.data;
  const cw = crossword.data;
  const cards: GameCard[] = [
    {
      id: "battle", href: "/battle", icon: <BattleIcon size={44} />, name: "VIZU Battle", desc: t("games.battleDesc"), difficulty: 2, difficultyKey: "games.diffMedium",
      modes: t("games.battleModes"), players: t("games.twoPlayers"),
      best: b?.played ? t("games.battleBest", { points: b.player.points }) : t("games.noBest"),
      rating: b ? `${b.rank.title}` : "–",
    },
    {
      id: "shashka", href: "/spiele/shashka", icon: <ShashkaIcon size={44} />, name: t("games.shashkaName"), desc: t("games.shashkaDesc"), difficulty: 3, difficultyKey: "games.diffHard",
      modes: t("games.shashkaModes"), players: t("games.twoPlayers"),
      best: d && d.games > 0 ? t("games.shashkaBest", { rating: d.peak_rating, rank: language === "uz" ? d.rank.name_uz : d.rank.name }) : t("games.noBest"),
      rating: d ? `${t("games.elo")} ${d.rating}` : "–",
    },
    // the admin can switch the crossword off: then its card disappears for students
    ...(cw?.enabled === false ? [] : [{
      id: "crossword", href: "/spiele/kreuzwortraetsel", icon: <CrosswordIcon size={44} />, name: cw?.settings.title || t("games.cwHubName"), desc: t("games.cwHubDesc"), difficulty: 1 as const,
      difficultyKey: "games.diffEasy", modes: t("games.cwHubModes"), players: t("games.cwHubSolo"),
      best: cw && cw.summary.rooms_completed > 0 ? t("games.cwHubBest", { done: cw.summary.rooms_completed, points: cw.summary.total_score }) : t("games.noBest"),
      rating: cw ? t("games.cwHubRating", { percent: cw.summary.completion_percent }) : "–",
    }]),
  ];

  return (
    <div className="mx-auto max-w-5xl space-y-6" data-testid="games-hub">
      <div>
        <h1 className="bt-display text-4xl sm:text-6xl" data-testid="games-title">{t("games.hubTitle")}</h1>
        <p className="mt-3 max-w-2xl text-sm text-white/75 sm:text-base">{t("games.hubLead")}</p>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        {cards.map((c) => (
          <GlassPanel key={c.id} strong className="flex flex-col gap-4 p-5 sm:p-6" data-testid="game-card" data-game={c.id}>
            <div className="flex items-center gap-4">
              <span className="grid h-[72px] w-[72px] shrink-0 place-items-center rounded-2xl bg-[var(--bt-gold)]/10 ring-1 ring-[var(--bt-gold)]/40 shadow-[var(--bt-glow-gold)]">{c.icon}</span>
              <div className="min-w-0">
                <h2 className="text-2xl font-black leading-tight">{c.name}</h2>
                <p className="mt-1 flex items-center gap-1" aria-label={`${t("games.difficultyLabel")}: ${t(c.difficultyKey)}`} data-testid="game-difficulty">
                  {[1, 2, 3].map((n) => <Star key={n} size={14} aria-hidden="true" className={cn(n <= c.difficulty ? "fill-[var(--bt-gold)] text-[var(--bt-gold)]" : "text-white/25")} />)}
                  <span className="ml-1 text-xs font-bold text-white/70">{t(c.difficultyKey)}</span>
                </p>
              </div>
            </div>
            <p className="text-sm leading-relaxed text-white/75">{c.desc}</p>
            <dl className="grid grid-cols-2 gap-2 text-xs">
              <Fact icon={<Swords size={13} />} label={t("games.modesLabel")} value={c.modes} />
              <Fact icon={<Users size={13} />} label={t("games.playersLabel")} value={c.players} />
              <Fact icon={<Trophy size={13} />} label={t("games.bestLabel")} value={c.best} testid="game-best" />
              <Fact icon={<Star size={13} />} label={t("games.ratingLabel")} value={c.rating} testid="game-rating" />
            </dl>
            <Link href={c.href} prefetch={false} data-testid={`play-${c.id}`}
                  className="bt-btn-start mt-auto inline-flex h-12 items-center justify-center gap-2 rounded-2xl text-base font-black uppercase tracking-wider">
              {t("games.play")} <ArrowRight size={18} aria-hidden="true" />
            </Link>
          </GlassPanel>
        ))}
      </div>
      <p className="text-center text-xs text-white/45">{t("games.hubMore")}</p>
    </div>
  );
}

function Fact({ icon, label, value, testid }: { icon: React.ReactNode; label: string; value: string; testid?: string }) {
  return (
    <div className="rounded-xl bg-white/5 px-3 py-2">
      <dt className="flex items-center gap-1 text-[10px] font-bold uppercase tracking-wide text-white/50"><span className="text-[var(--bt-gold)]" aria-hidden="true">{icon}</span>{label}</dt>
      <dd className="mt-0.5 font-bold text-white" data-testid={testid}>{value}</dd>
    </div>
  );
}
