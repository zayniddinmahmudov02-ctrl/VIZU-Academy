"use client";

import type { LmsResource } from "@/features/lms/types";
import { resolveMediaUrl } from "@/lib/media";

/** The pictures of a Mein-Weg sheet (Frage des Themas, Lesen, Hören, Schreiben, Sprechen): large, framed in the level colour like the
 * illustration of a book slide. Wortschatz, Grammatik and Natijalar show none. A click opens the picture full size in a new tab. */
export default function WegIllustration({ images }: { images: LmsResource[] }) {
  const shown = images.filter((r) => r.file_url);
  if (shown.length === 0) return null;
  const cols = shown.length === 1 ? "mx-auto max-w-2xl" : shown.length === 2 ? "sm:grid-cols-2" : "sm:grid-cols-2 lg:grid-cols-3";
  return (
    <ul className={`grid gap-4 ${cols}`} data-testid="lms-gallery">
      {shown.map((r) => {
        const url = resolveMediaUrl(r.file_url as string);
        if (!url) return null;
        return (
          <li key={r.id} data-testid="lms-gallery-image">
            <a href={url} target="_blank" rel="noopener noreferrer" aria-label={r.title}
               className="block overflow-hidden rounded-2xl border-[3px] border-[color-mix(in_srgb,var(--lv)_40%,#fff)] bg-white p-2 shadow-[0_6px_22px_#1b2a5516] transition hover:border-[var(--lv)]">
              {/* eslint-disable-next-line @next/next/no-img-element -- signed, short-lived URL; not for the image optimiser */}
              <img src={url} alt={r.title} className={`mx-auto block w-full rounded-xl object-contain ${shown.length === 1 ? "h-56 sm:h-72" : "h-44 sm:h-52"}`} loading="lazy" />
            </a>
          </li>
        );
      })}
    </ul>
  );
}
