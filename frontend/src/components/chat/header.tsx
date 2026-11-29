import { useState } from "react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogClose,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogPanel,
  DialogPopup,
  DialogTitle,
} from "@/components/ui/dialog";
import GithubIcon from "@/components/ui/github-icon";
import InfoCircleIcon from "@/components/ui/info-circle-icon";
import TrashIcon from "@/components/ui/trash-icon";
import { LAWS } from "@/lib/chat";
import { IconAction } from "./icon-action";

const REPO = "https://github.com/PedroFabricioVeiga/br-data-law-assistant";

function AboutDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogPopup>
        <DialogHeader>
          <DialogTitle className="font-display text-3xl">
            Sobre a <span className="text-brand-gradient italic">Lexa</span>
          </DialogTitle>
          <DialogDescription>Um assistente que responde só com o texto vigente das leis, e mostra de onde tirou cada frase.</DialogDescription>
        </DialogHeader>
        <DialogPanel className="space-y-4 text-sm leading-relaxed">
          <ul className="space-y-2">
            {LAWS.map((law) => (
              <li key={law.id} className="flex items-baseline justify-between gap-3 rounded-xl border border-border bg-muted/40 px-3 py-2">
                <span>
                  <span className="font-medium text-lilac">{law.short}</span> · {law.name}
                </span>
                <a href={law.url} target="_blank" rel="noreferrer" className="shrink-0 text-muted-foreground text-xs underline-offset-4 hover:text-pink hover:underline">
                  Lei {law.number}
                </a>
              </li>
            ))}
          </ul>
          <p className="text-muted-foreground">
            Como funciona: a pergunta vira um vetor, os artigos mais próximos são buscados no PostgreSQL com pgvector e o Gemini responde
            usando apenas esses artigos. Respostas sem citação, ou com citação de um artigo que não foi encontrado, são descartadas.
          </p>
          <p className="text-muted-foreground">Não é aconselhamento jurídico.</p>
        </DialogPanel>
        <DialogFooter>
          <Button variant="outline" render={<a href={REPO} target="_blank" rel="noreferrer" />}>
            Ver o código
          </Button>
          <DialogClose render={<Button />}>Entendi</DialogClose>
        </DialogFooter>
      </DialogPopup>
    </Dialog>
  );
}

function ClearDialog({ open, onOpenChange, onConfirm }: { open: boolean; onOpenChange: (open: boolean) => void; onConfirm: () => void }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogPopup>
        <DialogHeader>
          <DialogTitle>Limpar a conversa?</DialogTitle>
          <DialogDescription>As perguntas e respostas desta conversa serão apagadas da tela.</DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <DialogClose render={<Button variant="ghost" />}>Cancelar</DialogClose>
          <Button
            variant="destructive"
            onClick={() => {
              onConfirm();
              onOpenChange(false);
            }}
          >
            Limpar
          </Button>
        </DialogFooter>
      </DialogPopup>
    </Dialog>
  );
}

export function Header({ canClear, onClear }: { canClear: boolean; onClear: () => void }) {
  const [about, setAbout] = useState(false);
  const [clear, setClear] = useState(false);

  return (
    <header className="sticky top-0 z-10 border-border/60 border-b bg-background/70 backdrop-blur-xl">
      <div className="mx-auto flex h-14 max-w-3xl items-center justify-between px-4">
        <div className="flex items-center gap-2.5">
          <span aria-hidden="true" className="flex size-8 items-center justify-center rounded-xl bg-brand-gradient font-display text-primary-foreground text-xl italic">
            §
          </span>
          <span className="leading-tight">
            <span className="block font-display text-xl">Lexa</span>
            <span className="block text-[0.68rem] text-muted-foreground uppercase tracking-[0.18em]">LGPD · LAI · Marco Civil</span>
          </span>
        </div>
        <nav className="flex items-center gap-0.5">
          <IconAction icon={TrashIcon} label="Limpar conversa" ariaLabel="Limpar conversa" onClick={() => setClear(true)} disabled={!canClear} />
          <IconAction icon={InfoCircleIcon} label="Sobre" ariaLabel="Sobre a Lexa" onClick={() => setAbout(true)} />
          <IconAction icon={GithubIcon} label="Código no GitHub" ariaLabel="Código no GitHub" href={REPO} />
        </nav>
      </div>
      <AboutDialog open={about} onOpenChange={setAbout} />
      <ClearDialog open={clear} onOpenChange={setClear} onConfirm={onClear} />
    </header>
  );
}
