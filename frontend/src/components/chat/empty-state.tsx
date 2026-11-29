import { useRef } from "react";
import { Badge } from "@/components/ui/badge";
import MessageCircleIcon from "@/components/ui/message-circle-icon";
import type { AnimatedIconHandle } from "@/components/ui/types";
import { LAWS, type LawId } from "@/lib/chat";

export const EXAMPLES: { law: LawId; question: string }[] = [
  { law: "lgpd", question: "Posso pedir para uma empresa apagar meus dados pessoais?" },
  { law: "lgpd", question: "O que é dado pessoal sensível?" },
  { law: "lai", question: "Qual o prazo para um órgão público responder a um pedido de informação?" },
  { law: "marco-civil", question: "Por quanto tempo o provedor de conexão deve guardar os registros?" },
];

function ExampleCard({ law, question, index, onPick }: { law: LawId; question: string; index: number; onPick: () => void }) {
  const icon = useRef<AnimatedIconHandle>(null);
  return (
    <button
      type="button"
      onClick={onPick}
      onMouseEnter={() => icon.current?.startAnimation()}
      onMouseLeave={() => icon.current?.stopAnimation()}
      style={{ animationDelay: `${120 + index * 70}ms` }}
      className="group flex animate-message-in flex-col gap-2 rounded-2xl border border-border bg-card/70 p-4 text-left backdrop-blur transition-all duration-300 hover:-translate-y-1 hover:border-lilac/50 hover:bg-card hover:shadow-[0_18px_40px_-24px_var(--lilac)] focus-visible:outline-2 focus-visible:outline-ring"
    >
      <span className="flex items-center justify-between">
        <Badge variant="outline" className="border-lilac/30 text-lilac">
          {LAWS.find((l) => l.id === law)?.short}
        </Badge>
        <MessageCircleIcon ref={icon} size={16} className="text-muted-foreground transition-colors group-hover:text-pink" aria-hidden="true" />
      </span>
      <span className="text-[0.92rem] leading-snug">{question}</span>
    </button>
  );
}

export function EmptyState({ onPick }: { onPick: (question: string, law: LawId) => void }) {
  return (
    <div className="mx-auto flex max-w-2xl flex-col items-center gap-8 pt-10 text-center sm:pt-16">
      <div className="animate-message-in space-y-4">
        <span className="mx-auto flex size-14 items-center justify-center rounded-2xl bg-brand-gradient font-display text-4xl text-primary-foreground italic shadow-[0_0_60px_-10px_var(--pink)]">
          §
        </span>
        <h1 className="font-display text-4xl leading-tight sm:text-5xl">
          Pergunte às <em className="text-brand-gradient">leis de dados</em> do Brasil
        </h1>
        <p className="mx-auto max-w-lg text-muted-foreground">
          Respostas só com o texto vigente da LGPD, da LAI e do Marco Civil, com cada artigo citado. Se a lei não cobre a
          pergunta, eu digo.
        </p>
      </div>
      <div className="grid w-full gap-3 sm:grid-cols-2">
        {EXAMPLES.map((example, index) => (
          <ExampleCard key={example.question} {...example} index={index} onPick={() => onPick(example.question, example.law)} />
        ))}
      </div>
    </div>
  );
}
