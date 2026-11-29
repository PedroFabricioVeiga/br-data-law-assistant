import { useRef, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import CheckedIcon from "@/components/ui/checked-icon";
import CopyIcon from "@/components/ui/copy-icon";
import RefreshIcon from "@/components/ui/refresh-icon";
import ShieldCheck from "@/components/ui/shield-check";
import SparklesIcon from "@/components/ui/sparkles-icon";
import { toastManager } from "@/components/ui/toast";
import type { AnimatedIconHandle } from "@/components/ui/types";
import type { AskResult } from "@/lib/api";
import { LAWS, type LawId, splitAnswer } from "@/lib/chat";
import { CitationChip } from "./citation-chip";
import { IconAction } from "./icon-action";
import { Thinking } from "./thinking";

export type ChatMessage =
  | { id: string; role: "user"; question: string; laws: LawId[] }
  | {
      id: string;
      role: "assistant";
      question: string;
      laws: LawId[];
      status: "loading" | "done" | "error";
      result?: AskResult;
      error?: string;
    };

function LawBadges({ laws }: { laws: LawId[] }) {
  if (!laws.length) return null;
  return (
    <span className="flex flex-wrap justify-end gap-1">
      {laws.map((id) => (
        <Badge key={id} variant="outline" className="border-pink/40 text-pink">
          @{LAWS.find((l) => l.id === id)?.short}
        </Badge>
      ))}
    </span>
  );
}

export function UserMessage({ message }: { message: Extract<ChatMessage, { role: "user" }> }) {
  return (
    <div className="flex animate-message-in flex-col items-end gap-1.5">
      <LawBadges laws={message.laws} />
      <p className="max-w-[85%] rounded-2xl rounded-br-md border border-lilac/25 bg-lilac/12 px-4 py-2.5 text-[0.95rem] leading-relaxed shadow-[0_8px_30px_-18px_var(--lilac)]">
        {message.question}
      </p>
    </div>
  );
}

function Avatar() {
  const icon = useRef<AnimatedIconHandle>(null);
  return (
    <span
      aria-hidden="true"
      onMouseEnter={() => icon.current?.startAnimation()}
      className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-full bg-brand-gradient text-primary-foreground shadow-[0_0_24px_-6px_var(--pink)]"
    >
      <SparklesIcon ref={icon} size={16} />
    </span>
  );
}

function CopyAction({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    toastManager.add({ title: "Resposta copiada", type: "success" });
    window.setTimeout(() => setCopied(false), 1800);
  };
  return (
    <IconAction
      icon={copied ? CheckedIcon : CopyIcon}
      label={copied ? "Copiado!" : "Copiar resposta"}
      ariaLabel="Copiar resposta"
      onClick={copy}
      iconSize={16}
      className={copied ? "text-pink" : undefined}
    />
  );
}

function Answer({ result, onRetry }: { result: AskResult; onRetry: () => void }) {
  const urls = new Map(result.citations.map((c) => [c.ref, c.source_url]));
  return (
    <div className="space-y-3">
      <p className="whitespace-pre-line text-[0.95rem] leading-7">
        {splitAnswer(result.answer).map((segment, i) =>
          segment.type === "text" ? (
            <span key={i}>{segment.text}</span>
          ) : (
            segment.refs.map((ref) => <CitationChip key={`${i}-${ref}`} reference={ref} url={urls.get(ref)} />)
          ),
        )}
      </p>
      {result.citations.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5 border-border/60 border-t pt-3">
          <span className="mr-1 text-muted-foreground text-xs uppercase tracking-wider">Fontes</span>
          {result.citations.map((c) => (
            <CitationChip key={c.ref} reference={c.ref} url={c.source_url} />
          ))}
        </div>
      )}
      <div className="-ml-2 flex gap-0.5">
        <CopyAction text={result.answer} />
        <IconAction icon={RefreshIcon} label="Perguntar de novo" ariaLabel="Perguntar de novo" onClick={onRetry} iconSize={16} />
      </div>
    </div>
  );
}

function Refusal({ text, onRetry }: { text: string; onRetry: () => void }) {
  const icon = useRef<AnimatedIconHandle>(null);
  return (
    <div
      onMouseEnter={() => icon.current?.startAnimation()}
      className="rounded-2xl border border-salmon/35 bg-salmon/8 p-4 shadow-[0_10px_40px_-24px_var(--salmon)]"
    >
      <div className="flex items-center gap-2 font-medium text-salmon">
        <ShieldCheck ref={icon} size={18} aria-hidden="true" />
        Prefiro não inventar
      </div>
      <p className="mt-1.5 text-[0.93rem] leading-relaxed">{text}</p>
      <p className="mt-2 text-muted-foreground text-sm">
        Tente reformular a pergunta ou escolher a lei com <span className="text-pink">@</span>.
      </p>
      <Button variant="ghost" size="sm" className="mt-2 -ml-2 text-muted-foreground" onClick={onRetry}>
        Perguntar de novo
      </Button>
    </div>
  );
}

export function AssistantMessage({
  message,
  onRetry,
}: {
  message: Extract<ChatMessage, { role: "assistant" }>;
  onRetry: () => void;
}) {
  return (
    <div className="flex animate-message-in gap-3">
      <Avatar />
      <div className="min-w-0 flex-1 pt-1">
        {message.status === "loading" && <Thinking />}
        {message.status === "error" && (
          <div role="alert" className="rounded-2xl border border-destructive/40 bg-destructive/8 p-4 text-sm">
            <p className="font-medium">Algo deu errado</p>
            <p className="mt-1 text-muted-foreground">{message.error}</p>
            <Button variant="outline" size="sm" className="mt-3" onClick={onRetry}>
              Tentar de novo
            </Button>
          </div>
        )}
        {message.status === "done" &&
          message.result &&
          (message.result.refused ? (
            <Refusal text={message.result.answer} onRetry={onRetry} />
          ) : (
            <Answer result={message.result} onRetry={onRetry} />
          ))}
      </div>
    </div>
  );
}
