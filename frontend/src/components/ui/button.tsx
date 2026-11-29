import { ButtonHTMLAttributes, forwardRef } from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { Loader2 } from "lucide-react";

import { cn } from "@/lib/utils";

/** The one button: default / hover (background, shadow, icon nudge) / press (scale 0.97) / focus ring / loading / disabled.
 * Hover and press apply unless disabled (`not-disabled:`, so a link or a card's call to action styled as a button behaves the same);
 * motion is dropped for prefers-reduced-motion. */
export const buttonVariants = cva(
  "relative inline-flex select-none items-center justify-center gap-2 whitespace-nowrap rounded-button text-sm font-semibold transition-[background-color,border-color,color,box-shadow,scale,opacity] duration-150 ease-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue focus-visible:ring-offset-2 focus-visible:ring-offset-surface-bg motion-safe:not-disabled:active:scale-[0.97] disabled:cursor-not-allowed disabled:opacity-50 aria-busy:opacity-80 [&_svg]:shrink-0 [&_svg]:transition-transform [&_svg]:duration-200",
  {
    variants: {
      variant: {
        primary: "bg-brand-600 text-white shadow-sm not-disabled:hover:bg-brand-700 not-disabled:hover:shadow-md",
        secondary: "bg-surface-card text-text-primary shadow-sm ring-1 ring-surface-border not-disabled:hover:bg-surface-hover not-disabled:hover:shadow-md",
        outline: "bg-transparent text-accent-blue ring-1 ring-inset ring-accent-blue/45 not-disabled:hover:bg-accent-blue/10",
        ghost: "bg-transparent text-text-secondary not-disabled:hover:bg-surface-hover not-disabled:hover:text-text-primary",
        danger: "bg-red-600 text-white shadow-sm not-disabled:hover:bg-red-700 not-disabled:hover:shadow-md",
        destructive: "bg-red-600 text-white shadow-sm not-disabled:hover:bg-red-700 not-disabled:hover:shadow-md",
        // the coloured brand buttons; the text colour keeps WCAG AA on each (dark text on emerald and gold)
        navy: "bg-[#0b1225] text-white shadow-sm ring-1 ring-inset ring-white/15 not-disabled:hover:bg-[#1b2a52] not-disabled:hover:shadow-md dark:bg-[#22345f] dark:not-disabled:hover:bg-[#2c437a]",
        purple: "bg-violet-600 text-white shadow-sm not-disabled:hover:bg-violet-700 not-disabled:hover:shadow-md",
        success: "bg-success text-[#0b1225] shadow-sm not-disabled:hover:bg-emerald-400 not-disabled:hover:shadow-md",
        gold: "bg-accent-gold text-[#0b1225] shadow-sm not-disabled:hover:bg-[#e2c35a] not-disabled:hover:shadow-md",
      },
      size: {
        // 44 px is the touch target; the small size grows to it on touch screens
        sm: "h-[36px] px-3.5 text-xs pointer-coarse:min-h-[44px]",
        md: "h-[44px] px-5",
        lg: "h-[52px] px-7 text-base",
        /** icon only: give it an aria-label */
        icon: "size-[44px] shrink-0 p-0",
      },
      fullWidth: {
        true: "w-full",
      },
    },
    compoundVariants: [{ size: ["sm", "md", "lg"], class: "motion-safe:not-disabled:hover:[&_svg]:translate-x-0.5" }],
    defaultVariants: {
      variant: "primary",
      size: "md",
    },
  },
);

/** The text colour of a coloured button for an element INSIDE a link: the global `a { color: inherit }` beats colour classes on the
 * <a> itself, so a link styled as a button wraps its label in a span with this class. */
export const buttonInk = {
  primary: "text-white",
  navy: "text-white",
  purple: "text-white",
  success: "text-[#0b1225]",
  gold: "text-[#0b1225]",
} as const;

type Props = ButtonHTMLAttributes<HTMLButtonElement> &
  VariantProps<typeof buttonVariants> & {
    /** spinner over the label: the size stays, further clicks are blocked */
    loading?: boolean;
  };

const Button = forwardRef<HTMLButtonElement, Props>(
  ({ className, variant, size, fullWidth, loading = false, disabled, children, ...props }, ref) => {
    return (
      <button
        ref={ref}
        className={cn(buttonVariants({ variant, size, fullWidth }), className)}
        disabled={disabled || loading}
        aria-busy={loading || undefined}
        {...props}
      >
        {loading ? (
          <>
            <span aria-hidden="true" className="absolute inset-0 grid place-items-center">
              <Loader2 size={18} className="animate-spin" />
            </span>
            {/* the label keeps the width; it stays readable for screen readers */}
            <span className="contents text-transparent [&>*]:opacity-0">{children}</span>
          </>
        ) : children}
      </button>
    );
  },
);

Button.displayName = "Button";

export default Button;
