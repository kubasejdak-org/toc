import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

const VARIANTS = {
  neutral: "border-border bg-muted/50 text-muted-foreground",
  success: "border-status-success/30 bg-status-success/10 text-status-success",
  warning: "border-status-warning/30 bg-status-warning/10 text-status-warning",
  danger: "border-status-danger/30 bg-status-danger/10 text-status-danger",
  info: "border-status-info/30 bg-status-info/10 text-status-info",
};

export type BadgeVariant = keyof typeof VARIANTS;

/** A pill with a text label. State is never conveyed by colour alone: always pass text, optionally an icon. */
export function Badge({
  variant = "neutral",
  className,
  ...props
}: ComponentProps<"span"> & { variant?: BadgeVariant }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium whitespace-nowrap [&_svg]:size-3",
        VARIANTS[variant],
        className,
      )}
      {...props}
    />
  );
}
