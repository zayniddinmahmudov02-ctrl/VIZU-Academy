import { ButtonHTMLAttributes, forwardRef } from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { Loader2 } from "lucide-react";

import { cn } from "@/lib/utils";

/** The one button: default / hover (background, shadow, icon nudge) / press (scale 0.97) / focus ring / loading / disabled.
 * Hover and press only apply while the button is enabled; motion is dropped for prefers-reduced-motion. */
export const buttonVariants = cva(
  "relative inline-flex select-none items-center justify-center gap-2 whitespace-nowrap rounded-button text-sm font-semibold transition-[background-color,border-color,color,box-shadow,scale,opacity] duration-150 ease-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue focus-visible:ring-offset-2 focus-visible:ring-offset-surface-bg motion-safe:enabled:active:scale-[0.97] disabled:cursor-not-allowed disabled:opacity-50 aria-busy:opacity-80 [&_svg]:shrink-0 [&_svg]:transition-transform [&_svg]:duration-200",
  {
    variants: {
      variant: {
        primary: "bg-brand-600 text-white shadow-sm enabled:hover:bg-brand-700 enabled:hover:shadow-md",
        secondary: "bg-surface-card text-text-primary shadow-sm ring-1 ring-surface-border enabled:hover:bg-surface-hover enabled:hover:shadow-md",
        outline: "bg-transparent text-accent-blue ring-1 ring-inset ring-accent-blue/45 enabled:hover:bg-accent-blue/10",
        ghost: "bg-transparent text-text-secondary enabled:hover:bg-surface-hover enabled:hover:text-text-primary",
        danger: "bg-red-600 text-white shadow-sm enabled:hover:bg-red-700 enabled:hover:shadow-md",
        destructive: "bg-red-600 text-white shadow-sm enabled:hover:bg-red-700 enabled:hover:shadow-md",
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
    compoundVariants: [{ size: ["sm", "md", "lg"], class: "motion-safe:enabled:hover:[&_svg]:translate-x-0.5" }],
    defaultVariants: {
      variant: "primary",
      size: "md",
    },
  },
);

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
