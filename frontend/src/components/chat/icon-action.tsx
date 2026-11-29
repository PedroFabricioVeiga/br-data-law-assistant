import { type ComponentType, type ReactNode, type RefAttributes, useRef } from "react";
import { Button, buttonVariants } from "@/components/ui/button";
import { Tooltip, TooltipPopup, TooltipTrigger } from "@/components/ui/tooltip";
import type { AnimatedIconHandle, AnimatedIconProps } from "@/components/ui/types";
import { cn } from "@/lib/utils";

export type AnimatedIcon = ComponentType<AnimatedIconProps & RefAttributes<AnimatedIconHandle>>;

type IconActionProps = {
  icon: AnimatedIcon;
  label: ReactNode;
  ariaLabel: string;
  onClick?: () => void;
  href?: string;
  disabled?: boolean;
  className?: string;
  iconSize?: number;
};

/** Ghost icon button with a tooltip; the icon animates while the whole button is hovered or focused. */
export function IconAction({ icon: Icon, label, ariaLabel, onClick, href, disabled, className, iconSize = 18 }: IconActionProps) {
  const icon = useRef<AnimatedIconHandle>(null);
  const animate = {
    onMouseEnter: () => icon.current?.startAnimation(),
    onMouseLeave: () => icon.current?.stopAnimation(),
    onFocus: () => icon.current?.startAnimation(),
    onBlur: () => icon.current?.stopAnimation(),
  };
  const content = <Icon ref={icon} size={iconSize} aria-hidden="true" />;
  const classes = cn(
    "text-muted-foreground transition-colors hover:text-foreground focus-visible:text-foreground",
    className,
  );

  return (
    <Tooltip>
      <TooltipTrigger
        render={
          href ? (
            <a
              href={href}
              target="_blank"
              rel="noreferrer"
              aria-label={ariaLabel}
              className={cn(buttonVariants({ variant: "ghost", size: "icon" }), classes)}
              {...animate}
            >
              {content}
            </a>
          ) : (
            <Button variant="ghost" size="icon" aria-label={ariaLabel} onClick={onClick} disabled={disabled} className={classes} {...animate}>
              {content}
            </Button>
          )
        }
      />
      <TooltipPopup>{label}</TooltipPopup>
    </Tooltip>
  );
}
