import { useRef } from "react";
import ExternalLinkIcon from "@/components/ui/external-link-icon";
import { Tooltip, TooltipPopup, TooltipTrigger } from "@/components/ui/tooltip";
import type { AnimatedIconHandle } from "@/components/ui/types";
import { formatRef, lawOfRef } from "@/lib/chat";
import { cn } from "@/lib/utils";

type CitationChipProps = { reference: string; url?: string; className?: string };

/** A cited article: hover shows the law, click opens the official Planalto text. */
export function CitationChip({ reference, url, className }: CitationChipProps) {
  const icon = useRef<AnimatedIconHandle>(null);
  const law = lawOfRef(reference);
  const href = url ?? law?.url;

  return (
    <Tooltip>
      <TooltipTrigger
        render={
          <a
            href={href}
            target="_blank"
            rel="noreferrer"
            aria-label={`${formatRef(reference)}, abrir no Planalto`}
            onMouseEnter={() => icon.current?.startAnimation()}
            onMouseLeave={() => icon.current?.stopAnimation()}
            className={cn(
              "mx-0.5 inline-flex translate-y-[-1px] items-center gap-1 rounded-full border border-lilac/30 bg-lilac/10 px-2 py-0.5 align-middle font-medium text-[0.72rem] text-lilac leading-none",
              "transition-all duration-200 hover:-translate-y-0.5 hover:border-pink/60 hover:bg-pink/15 hover:text-pink hover:shadow-[0_6px_20px_-8px_var(--pink)]",
              className,
            )}
          >
            {formatRef(reference)}
            <ExternalLinkIcon ref={icon} size={11} aria-hidden="true" />
          </a>
        }
      />
      <TooltipPopup>
        <span className="block font-medium">{law?.name ?? reference}</span>
        <span className="block text-muted-foreground text-xs">
          {law ? `Lei ${law.number} · ` : ""}abrir o texto oficial no Planalto
        </span>
      </TooltipPopup>
    </Tooltip>
  );
}
