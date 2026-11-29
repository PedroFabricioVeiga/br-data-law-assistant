import { useCallback, useEffect, useRef, useState } from "react";
import { ChatComposer } from "@/components/chat/chat-composer";
import { EmptyState } from "@/components/chat/empty-state";
import { Header } from "@/components/chat/header";
import { AssistantMessage, type ChatMessage, UserMessage } from "@/components/chat/messages";
import { ToastProvider } from "@/components/ui/toast";
import { TooltipProvider } from "@/components/ui/tooltip";
import { ask } from "@/lib/api";
import type { LawId } from "@/lib/chat";

const newId = () => crypto.randomUUID();

export default function App() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const busy = messages.some((m) => m.role === "assistant" && m.status === "loading");
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  const answer = useCallback(async (assistantId: string, question: string, laws: LawId[]) => {
    try {
      const result = await ask(question, laws);
      setMessages((all) => all.map((m) => (m.id === assistantId ? { ...m, status: "done", result } : m)));
    } catch (error) {
      const text = error instanceof Error ? error.message : "Erro inesperado.";
      setMessages((all) => all.map((m) => (m.id === assistantId ? { ...m, status: "error", error: text } : m)));
    }
  }, []);

  const send = useCallback(
    (question: string, laws: LawId[]) => {
      const assistantId = newId();
      setMessages((all) => [
        ...all,
        { id: newId(), role: "user", question, laws },
        { id: assistantId, role: "assistant", question, laws, status: "loading" },
      ]);
      void answer(assistantId, question, laws);
    },
    [answer],
  );

  const retry = useCallback(
    (id: string) => {
      const target = messages.find((m) => m.id === id);
      if (!target || target.role !== "assistant" || busy) return;
      setMessages((all) => all.map((m) => (m.id === id ? { ...m, status: "loading", result: undefined, error: undefined } : m)));
      void answer(id, target.question, target.laws);
    },
    [messages, busy, answer],
  );

  return (
    <TooltipProvider>
      <ToastProvider>
        <div className="relative flex min-h-dvh flex-col overflow-hidden bg-background text-foreground">
          <div aria-hidden="true" className="pointer-events-none fixed inset-0 -z-0 overflow-hidden">
            <div className="absolute -top-40 left-1/2 h-[32rem] w-[52rem] -translate-x-1/2 animate-glow rounded-full bg-brand-gradient opacity-[0.13] blur-[120px]" />
            <div className="absolute -bottom-48 -left-24 h-[24rem] w-[30rem] animate-glow rounded-full bg-salmon opacity-[0.07] blur-[120px] [animation-delay:-4s]" />
          </div>

          <Header canClear={messages.length > 0 && !busy} onClear={() => setMessages([])} />

          <main className="relative z-0 mx-auto w-full max-w-3xl flex-1 px-4 pb-6">
            {messages.length === 0 ? (
              <EmptyState onPick={(question, law) => send(question, [law])} />
            ) : (
              <div className="space-y-7 pt-8">
                {messages.map((m) =>
                  m.role === "user" ? (
                    <UserMessage key={m.id} message={m} />
                  ) : (
                    <AssistantMessage key={m.id} message={m} onRetry={() => retry(m.id)} />
                  ),
                )}
              </div>
            )}
            <div ref={bottom} className="h-4" />
          </main>

          <footer className="sticky bottom-0 z-10 bg-gradient-to-t from-background via-background/95 to-transparent pt-6 pb-4">
            <div className="mx-auto max-w-3xl px-4">
              <ChatComposer busy={busy} onSend={send} />
            </div>
          </footer>
        </div>
      </ToastProvider>
    </TooltipProvider>
  );
}
