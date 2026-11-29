"use client";

import { Switch } from "@base-ui/react/switch";
import { motion } from "framer-motion";
import { Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";

import { iconChip } from "@/components/ui/icon-chip";
import { useHasMounted } from "@/hooks/use-mounted";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

type Props = {
  className?: string;
  /** "switch" = labelled slider (sidebar footer). "icon" = button matching the topbar icons. */
  variant?: "switch" | "icon";
};

export default function ThemeToggle({ className, variant = "switch" }: Props) {
  const { resolvedTheme, setTheme } = useTheme();
  const mounted = useHasMounted();
  const { t } = useTranslation();

  const isDark = mounted && resolvedTheme === "dark";

  if (variant === "icon") {
    return (
      <button
        type="button"
        onClick={() => setTheme(isDark ? "light" : "dark")}
        aria-label={t("header.themeToggle")}
        className={cn(iconChip, className)}
      >
        {/* both icons stacked: the theme class decides which one is turned in (no flash before mounting) */}
        <span aria-hidden="true" className="relative block size-[18px]">
          <Sun size={18} className="absolute inset-0 text-warning transition-all duration-200 motion-reduce:transition-none dark:-rotate-90 dark:scale-0 dark:opacity-0" />
          <Moon size={18} className="absolute inset-0 rotate-90 scale-0 text-accent-gold opacity-0 transition-all duration-200 motion-reduce:transition-none dark:rotate-0 dark:scale-100 dark:opacity-100" />
        </span>
      </button>
    );
  }

  return (
    <Switch.Root
      checked={isDark}
      onCheckedChange={(checked) => setTheme(checked ? "dark" : "light")}
      aria-label={t("header.themeToggle")}
      className={cn(
        "relative inline-flex h-9 w-16 shrink-0 items-center rounded-full bg-surface-hover p-0.5 ring-1 ring-surface-border transition-colors duration-200",
        className,
      )}
    >
      <motion.span
        className="flex h-7 w-7 items-center justify-center rounded-full bg-surface-card shadow-md"
        animate={{ x: isDark ? 28 : 0 }}
        transition={{ duration: 0.2, ease: "easeOut" }}
      >
        {isDark ? (
          <Moon size={14} className="text-accent-gold" strokeWidth={2.25} />
        ) : (
          <Sun size={14} className="text-warning" strokeWidth={2.25} />
        )}
      </motion.span>
    </Switch.Root>
  );
}
