import AuthGuard from "@/components/auth/auth-guard";
import GamesShell from "@/features/games/components/games-shell";

import "@/features/battle/battle.css";
import "@/features/games/games.css";

export const metadata = {
  title: "VIZU Spiele",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <AuthGuard>
      <GamesShell>{children}</GamesShell>
    </AuthGuard>
  );
}
