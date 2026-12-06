"use client";

import { useParams } from "next/navigation";

import MatchView from "@/features/games/checkers/components/match-view";

export default function ShashkaMatchPage() {
  const { matchId } = useParams<{ matchId: string }>();
  return <MatchView key={matchId} id={matchId} />;
}
