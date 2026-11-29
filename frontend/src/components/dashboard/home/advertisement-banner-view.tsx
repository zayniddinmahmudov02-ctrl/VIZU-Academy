"use client";

import { forwardRef, useState, type ReactNode } from "react";
import Image from "next/image";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowRight, Megaphone } from "lucide-react";

import { buttonVariants } from "@/components/ui/button";
import { API_URL } from "@/constants/api";
import { resolveMediaUrl } from "@/lib/media";
import { cn } from "@/lib/utils";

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

/** From 640 px every banner (picture, none, loading) is equally low: 150 px on tablets and low screens up to 190 px on tall desktops. */
export const BANNER_HEIGHT = "sm:h-[150px] lg:h-[clamp(150px,19vh,190px)]";

/** Our own uploads (absolute API address, a raster format) go through the Next image optimizer: a phone gets a small file, a big
 * screen a sharp one. Anything else — an external address, SVG, GIF — is shown as it is. */
function optimizable(url: string): boolean {
  return /^https?:\/\//.test(API_URL ?? "") && url.startsWith(`${API_URL}/uploads/`) && /\.(jpe?g|png|webp)$/i.test(url);
}

/** The banner picture: always whole and in its own proportions (never cropped or stretched). A phone shows it across the banner; from
 * 640 px the banner has a fixed low height and the picture is as wide as that height asks for. It is the first thing on the dashboard,
 * so it loads at once. If the optimizer ever fails, the original file is used. */
function BannerPicture({ src }: { src: string }) {
  const [failed, setFailed] = useState(false);
  return (
    <Image
      src={src}
      alt=""
      // only the placeholder proportions before the file arrives: the loaded picture keeps its own
      width={1600}
      height={900}
      sizes="(min-width: 640px) 420px, 100vw"
      loading="eager"
      fetchPriority="high"
      unoptimized={failed || !optimizable(src)}
      onError={() => setFailed(true)}
      // an explicit height (the banner's) from 640 px on: the width then follows from the picture's proportions
      className={`block h-auto max-h-[300px] w-full max-w-full object-contain object-center sm:max-h-none sm:w-auto ${BANNER_HEIGHT}`}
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
      className={`group relative flex w-full max-w-full overflow-hidden rounded-card bg-surface-card shadow-[var(--shadow-card)] ring-1 ring-surface-border transition-shadow duration-200 hover:shadow-[var(--shadow-card-hover)] focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-accent-blue/60 ${BANNER_HEIGHT} ${image ? "flex-col sm:flex-row" : "flex-row"}`}
    >
      {image ? (
        // Phone: the picture across the banner, text below. Wider: the picture at the banner's height (at most 45 % of the width).
        <div className="flex w-full shrink-0 items-center justify-center overflow-hidden bg-[#0b1225] sm:h-full sm:w-auto sm:max-w-[45%]">
          <BannerPicture key={image} src={image} />
        </div>
      ) : (
        // without a picture: the compact box (2026-11-05)
        <div className="relative w-[30%] min-h-[128px] shrink-0 overflow-hidden sm:w-[24%] sm:min-h-0">
          <div className="absolute inset-0 flex items-center justify-center bg-gradient-to-br from-[#0b1225] to-brand-700">
            <Megaphone size={32} aria-hidden="true" className="text-accent-gold" />
          </div>
        </div>
      )}

      {/* text and button: stacked, side by side when the banner is wide enough */}
      <div className="@container flex min-w-0 flex-1 items-center">
        <div className="flex w-full min-w-0 flex-col items-start gap-2 px-4 py-3 sm:px-6 @min-[620px]:flex-row @min-[620px]:items-center @min-[620px]:justify-between @min-[620px]:gap-6">
          <div className="min-w-0 space-y-1">
            {badge && <div>{badge}</div>}
            <h2 className="line-clamp-2 text-base font-extrabold leading-tight tracking-tight text-text-primary sm:text-xl 3xl:text-3xl">{title}</h2>
            {description && <p className="line-clamp-2 max-w-2xl text-xs leading-snug text-text-secondary sm:text-sm 3xl:text-lg">{description}</p>}
          </div>
          <span data-ui="button" className={cn(buttonVariants({ variant: "primary" }), "max-w-full shrink-0 whitespace-normal py-1.5 text-center group-hover:bg-brand-700 group-hover:shadow-md motion-safe:group-active:scale-[0.97] @min-[620px]:mr-2")}>
            {ctaText}
            <ArrowRight size={16} aria-hidden="true" className="group-hover:translate-x-[3px] motion-reduce:transition-none" />
          </span>
        </div>
      </div>

      <span aria-hidden="true" className="absolute inset-x-0 bottom-0 h-[3px] bg-gradient-to-r from-brand-600 to-accent-gold" />
    </motion.a>
  );
});

export default AdvertisementBannerView;
