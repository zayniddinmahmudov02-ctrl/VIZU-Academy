"use client";

import { notFound, useParams } from "next/navigation";

import RoomView from "@/features/games/crossword/components/room-view";

export default function CrosswordRoomPage() {
  const { number } = useParams<{ number: string }>();
  const n = Number(number);
  if (!Number.isInteger(n) || n < 1 || n > 99) notFound();
  return <RoomView key={n} number={n} />;
}
