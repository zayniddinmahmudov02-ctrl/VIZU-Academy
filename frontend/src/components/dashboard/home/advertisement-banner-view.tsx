"use client";

import { forwardRef, useState, type ReactNode } from "react";
import Image from "next/image";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowRight, Megaphone } from "lucide-react";

import { API_URL } from "@/constants/api";
import { resolveMediaUrl } from "@/lib/media";

interface Props {
  title: string;
  description?: string | null;
  imageUrl?: string | null;
  ctaText: string;
  /** Where the banner leads. External (tracking) links open in a new tab. */
  href?: string;
  external?: boolean;
  /** Small label above the title (e.g. "Werbung"). */
  badge?: ReactNode;
  /** Slide-in on mount (default). The carousel turns it off for slides it
   * reveals itself and for the static shard copies of the glass effect. */
  animateIn?: boolean;
  /** Internal links: in-app navigation + click tracking. */
  onClick?: (event: React.MouseEvent<HTMLAnchorElement>) => void;
}

/** Our own uploads (absolute API address, a raster format) go through the Next image optimizer: a phone gets a small file, a big
 * screen a sharp one. Anything else — an external address, SVG, GIF — is shown as it is. */
function optimizable(url: string): boolean {
  return /^https?:\/\//.test(API_URL ?? "") && url.startsWith(`${API_URL}/uploads/`) && /\.(jpe?g|png|webp)$/i.test(url);
}

/** The banner picture: always whole and in its own proportions (never cropped or stretched); the height cap only shrinks a tall one. It
 * is the first thing on the dashboard, so it loads at once. If the optimizer ever fails, the original file is used. */
function BannerPicture({ src }: { src: string }) {
  const [failed, setFailed] = useState(false);
  return (
    <Image
      src={src}
      alt=""
      // only the placeholder proportions before the file arrives: the loaded picture keeps its own
      width={1600}
      height={900}
      sizes="(min-width: 1536px) 880px, (min-width: 1024px) 62vw, (min-width: 640px) 52vw, 100vw"
      loading="eager"
      fetchPriority="high"
      unoptimized={failed || !optimizable(src)}
      onError={() => setFailed(true)}
      className="block h-auto max-h-[360px] w-full max-w-full object-contain object-center sm:max-h-[400px] lg:max-h-[450px] 2xl:max-h-[520px]"
    />
  );
}

/** The dashboard "Werbung-Banner" — used by the real dashboard AND by the
 * admin "Vorschau", so the preview looks like what students see. The whole
 * banner is one link; reduced motion disables the slide-in. */
const AdvertisementBannerView = forwardRef<HTMLAnchorElement, Props>(function AdvertisementBannerView(
  { title, description, imageUrl, ctaText, href, external = false, badge, animateIn = true, onClick },
  ref,
) {
  const reduce = useReducedMotion();
  const image = resolveMediaUrl(imageUrl ?? null);

  return (
    <motion.a
      ref={ref}
      href={href || undefined}
      onClick={onClick}
      target={external ? "_blank" : undefined}
      rel={external ? "noopener noreferrer sponsored" : undefined}
      initial={!animateIn ? false : reduce ? { opacity: 0 } : { opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: "easeOut" }}
      className={`group relative flex w-full max-w-full overflow-hidden rounded-card bg-surface-card shadow-[var(--shadow-card)] ring-1 ring-surface-border transition-shadow duration-200 hover:shadow-[var(--shadow-card-hover)] focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-accent-blue/60 ${image ? "flex-col sm:flex-row" : "flex-row"}`}
    >
      {image ? (
        // Phone: the full banner width, text below; tablet: about half, text beside it; desktop: the larger part.
        <div className="flex w-full shrink-0 items-center justify-center overflow-hidden bg-surface-hover sm:w-[52%] lg:w-[62%]">
          <BannerPicture key={image} src={image} />
        </div>
      ) : (
        // without a picture: the compact box (2026-11-05)
        <div className="relative w-[34%] min-h-[128px] shrink-0 overflow-hidden sm:w-[36%] sm:min-h-[156px]">
          <div className="absolute inset-0 flex items-center justify-center bg-gradient-to-br from-[#0b1225] to-brand-700">
            <Megaphone size={32} aria-hidden="true" className="text-accent-gold" />
          </div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col justify-center gap-1 px-4 py-4 sm:gap-2 sm:px-7">
        {badge && <div>{badge}</div>}
        <h2 className="text-base font-extrabold leading-tight tracking-tight text-text-primary sm:text-[22px]">{title}</h2>
        {description && <p className="line-clamp-2 max-w-xl text-xs leading-snug text-text-secondary sm:text-sm">{description}</p>}
        <span className="mt-2 inline-flex min-h-[44px] w-fit max-w-full items-center gap-2 rounded-button bg-brand-600 px-4 py-2 text-sm font-bold text-white shadow-sm transition-[background-color,box-shadow,scale] duration-200 group-hover:bg-brand-700 group-hover:shadow-md motion-safe:group-active:scale-[0.97]">
          {ctaText}
          <ArrowRight size={16} aria-hidden="true" className="shrink-0 transition-transform duration-200 group-hover:translate-x-[3px] motion-reduce:transition-none" />
        </span>
      </div>

      <span aria-hidden="true" className="absolute inset-x-0 bottom-0 h-[3px] bg-gradient-to-r from-brand-600 to-accent-gold" />
    </motion.a>
  );
});

export default AdvertisementBannerView;
