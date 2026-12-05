"use client";

import { useParams } from "next/navigation";

import ReplayView from "@/features/games/checkers/components/replay-view";

export default function DameReplayPage() {
  const { matchId } = useParams<{ matchId: string }>();
  return <ReplayView key={matchId} id={matchId} />;
}
