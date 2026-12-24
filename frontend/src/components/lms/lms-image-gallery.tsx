"use client";

import type { LmsResource } from "@/features/lms/types";
import { resolveMediaUrl } from "@/lib/media";
import { cn } from "@/lib/utils";

/** The book's pictures of one competency: a compact grid above the tasks (not the full-size list below them). The alt text is the
 * resource title; a click opens the picture full size in a new tab. */
export default function LmsImageGallery({ images }: { images: LmsResource[] }) {
  const shown = images.filter((r) => r.file_url);
  if (shown.length === 0) return null;
  return (
    <ul className={cn("grid gap-3", shown.length === 1 ? "max-w-xs" : shown.length === 2 ? "grid-cols-2" : "grid-cols-2 lg:grid-cols-3")} data-testid="lms-gallery">
      {shown.map((r) => {
        const url = resolveMediaUrl(r.file_url as string);
        if (!url) return null;
        return (
          <li key={r.id} data-testid="lms-gallery-image">
            <a href={url} target="_blank" rel="noopener noreferrer"
               className="block overflow-hidden rounded-2xl bg-white p-2 ring-1 ring-surface-border transition hover:ring-accent-blue/60">
              {/* eslint-disable-next-line @next/next/no-img-element -- signed, short-lived URL; not for the image optimiser */}
              <img src={url} alt={r.title} className="mx-auto block h-40 w-full object-contain sm:h-52" loading="lazy" />
            </a>
          </li>
        );
      })}
    </ul>
  );
}
