"use client";

import { useQuery } from "@tanstack/react-query";

import { LogoMark } from "@/components/common/logo";
import { getGoetheB1Info } from "@/features/vorbereitung/services/goethe-b1-service";

/** Footer of every Goethe B1 page: the VIZU logo and the disclaimer / credits of the material (GET /goethe-b1/info — public texts, never answers).
 * Only the VIZU logo is shown: no Goethe-Institut mark. */
export default function GoetheB1Footer() {
  const { data } = useQuery({ queryKey: ["goethe-b1-info"], queryFn: getGoetheB1Info, staleTime: 60 * 60 * 1000 });
  return (
    <footer className="mt-8 flex items-start gap-3 border-t border-surface-border pt-4 text-xs text-text-muted" data-testid="goethe-b1-footer">
      <LogoMark size={32} decorative />
      <div className="min-w-0 space-y-0.5">
        <p>{data?.disclaimer ?? "Unabhängiges Übungsmaterial der VIZU Academy – kein offizielles Material des Goethe-Instituts."}</p>
        <p>{data?.credits ?? "Bildsymbole: Twemoji, CC BY 4.0. Sprecherstimmen: computererzeugt (Supertonic)."}</p>
      </div>
    </footer>
  );
}
