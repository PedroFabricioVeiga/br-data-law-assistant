import { useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import {
  Composer,
  ComposerActionGroup,
  ComposerActions,
  ComposerInput,
  ComposerItem,
  type ComposerItemValue,
  ComposerList,
  ComposerPopup,
  ComposerSubmit,
  type ComposerValue,
} from "@/components/ui/composer";
import { Kbd } from "@/components/ui/kbd";
import SendIcon from "@/components/ui/send-icon";
import { Spinner } from "@/components/ui/spinner";
import { toastManager } from "@/components/ui/toast";
import type { AnimatedIconHandle } from "@/components/ui/types";
import { LAWS, type LawId, splitComposerValue } from "@/lib/chat";

const LAW_ITEMS: ComposerItemValue[] = LAWS.map((law) => ({
  id: law.id,
  label: law.short,
  description: `${law.name} · Lei ${law.number}`,
}));

type ChatComposerProps = { busy: boolean; onSend: (question: string, laws: LawId[]) => void };

export function ChatComposer({ busy, onSend }: ChatComposerProps) {
  const [value, setValue] = useState<ComposerValue>([]);
  const sendIcon = useRef<AnimatedIconHandle>(null);

  const submit = () => {
    const { question, laws } = splitComposerValue(value);
    if (!question) {
      toastManager.add({ title: "Escreva uma pergunta", description: "Use @ só para escolher a lei.", type: "warning" });
      return;
    }
    sendIcon.current?.startAnimation();
    onSend(question, laws);
    setValue([]);
  };

  return (
    <div className="space-y-2">
      <div className="rounded-[1.4rem] bg-brand-gradient p-px shadow-[0_20px_60px_-30px_var(--pink)] transition-shadow focus-within:shadow-[0_20px_70px_-22px_var(--pink)]">
        <div className="rounded-[calc(1.4rem-1px)] bg-card">
        <Composer
          value={value}
          onValueChange={setValue}
          onSubmit={submit}
          submitDisabled={busy}
          triggers={[{ character: "@", items: LAW_ITEMS }]}
          className="rounded-[calc(1.4rem-1px)] border-0 bg-card shadow-none"
        >
          <ComposerInput aria-label="Pergunta" placeholder="Pergunte sobre LGPD, LAI ou Marco Civil… use @ para escolher a lei" />
          <ComposerPopup>
            <ComposerList>
              {(item: ComposerItemValue) => (
                <ComposerItem key={item.id} value={item}>
                  <span className="min-w-0">
                    <span className="block truncate font-medium text-pink">@{item.label}</span>
                    <span className="block truncate text-muted-foreground text-xs">{item.description}</span>
                  </span>
                </ComposerItem>
              )}
            </ComposerList>
          </ComposerPopup>
          <ComposerActions>
            <ComposerActionGroup align="end">
              <ComposerSubmit
                render={
                  <Button
                    aria-label="Enviar pergunta"
                    size="icon"
                    className="rounded-full bg-brand-gradient text-primary-foreground transition-transform hover:scale-105 active:scale-95"
                    onMouseEnter={() => sendIcon.current?.startAnimation()}
                  >
                    {busy ? <Spinner className="size-4" /> : <SendIcon ref={sendIcon} size={16} aria-hidden="true" />}
                  </Button>
                }
              />
            </ComposerActionGroup>
          </ComposerActions>
        </Composer>
        </div>
      </div>
      <p className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-muted-foreground text-xs">
        <span>
          <Kbd>Enter</Kbd> envia
        </span>
        <span>
          <Kbd>Shift</Kbd> + <Kbd>Enter</Kbd> nova linha
        </span>
        <span>
          <Kbd>@</Kbd> escolhe a lei
        </span>
      </p>
    </div>
  );
}
