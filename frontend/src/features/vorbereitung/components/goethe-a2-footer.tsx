"use client";

import { useQuery } from "@tanstack/react-query";

import { LogoMark } from "@/components/common/logo";
import { getGoetheA2Info } from "@/features/vorbereitung/services/goethe-a2-service";

/** Footer of every Goethe A2 page: the VIZU logo and the two texts of the material (`disclaimer`, `credits` of vizu_a2_tests.json, served by
 * GET /goethe-a2/info — public texts, never answers). Only the VIZU logo is shown: no Goethe-Institut mark. */
export default function GoetheA2Footer() {
  const { data } = useQuery({ queryKey: ["goethe-a2-info"], queryFn: getGoetheA2Info, staleTime: 60 * 60 * 1000 });
  return (
    <footer className="mt-8 flex items-start gap-3 border-t border-surface-border pt-4 text-xs text-text-muted" data-testid="goethe-a2-footer">
      <LogoMark size={32} decorative />
      <div className="min-w-0 space-y-0.5">
        <p data-testid="goethe-a2-disclaimer">{data?.disclaimer ?? "Unabhängiges Übungsmaterial der VIZU Academy – kein offizielles Material des Goethe-Instituts."}</p>
        <p data-testid="goethe-a2-credits">{data?.credits ?? "Bildsymbole: Twemoji, CC BY 4.0. Sprecherstimmen: computererzeugt (Supertonic)."}</p>
      </div>
    </footer>
  );
}
