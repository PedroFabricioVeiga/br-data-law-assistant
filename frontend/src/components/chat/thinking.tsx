import { useEffect, useState } from "react";

const STEPS = ["Buscando nos artigos…", "Comparando com a sua pergunta…", "Escrevendo com as citações…"];

/** Animated "thinking" state; the caption advances while the request runs. */
export function Thinking() {
  const [step, setStep] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => setStep((s) => Math.min(s + 1, STEPS.length - 1)), 1800);
    return () => window.clearInterval(timer);
  }, []);

  return (
    <div role="status" aria-live="polite" className="flex items-center gap-3 py-1 text-muted-foreground text-sm">
      <span className="flex gap-1" aria-hidden="true">
        {[0, 1, 2].map((i) => (
          <span key={i} className="size-1.5 animate-dot rounded-full bg-brand-gradient" style={{ animationDelay: `${i * 0.15}s` }} />
        ))}
      </span>
      <span key={step} className="animate-message-in">
        {STEPS[step]}
      </span>
    </div>
  );
}
