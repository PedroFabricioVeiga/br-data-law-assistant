import type { ComposerValue } from "@/components/ui/composer";

export type LawId = "lgpd" | "lai" | "marco-civil";

export type Law = {
  id: LawId;
  short: string;
  name: string;
  number: string;
  url: string;
};

export const LAWS: readonly Law[] = [
  {
    id: "lgpd",
    short: "LGPD",
    name: "Lei Geral de Proteção de Dados",
    number: "13.709/2018",
    url: "https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm",
  },
  {
    id: "lai",
    short: "LAI",
    name: "Lei de Acesso à Informação",
    number: "12.527/2011",
    url: "https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2011/lei/l12527.htm",
  },
  {
    id: "marco-civil",
    short: "Marco Civil",
    name: "Marco Civil da Internet",
    number: "12.965/2014",
    url: "https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2014/lei/l12965.htm",
  },
];

const LAW_BY_ID = new Map(LAWS.map((law) => [law.id, law]));

/** Question text and the laws mentioned with `@` in the composer. */
export function splitComposerValue(value: ComposerValue): { question: string; laws: LawId[] } {
  const laws: LawId[] = [];
  let text = "";
  for (const part of value) {
    if (part.type === "text") {
      text += part.text;
    } else if (LAW_BY_ID.has(part.id as LawId) && !laws.includes(part.id as LawId)) {
      laws.push(part.id as LawId);
    }
  }
  return { question: text.replace(/\s+/g, " ").trim(), laws };
}

export type AnswerSegment = { type: "text"; text: string } | { type: "cite"; refs: string[] };

// Same rule as the backend guardrail: every article ref inside a bracket counts,
// including "[lai:art-16, § 1º]" and "[lai:art-14, lai:art-15]".
const BRACKET = /\[([^[\]]+)\]/g;
const REF = /[a-z][a-z-]*:art-\d+(?:-[A-Z])?/g;

export function splitAnswer(answer: string): AnswerSegment[] {
  const segments: AnswerSegment[] = [];
  let cursor = 0;
  const pushText = (text: string) => {
    if (!text) return;
    const last = segments.at(-1);
    if (last?.type === "text") last.text += text;
    else segments.push({ type: "text", text });
  };
  for (const match of answer.matchAll(BRACKET)) {
    const refs = [...new Set(match[1].match(REF) ?? [])];
    pushText(answer.slice(cursor, match.index));
    if (refs.length) segments.push({ type: "cite", refs });
    else pushText(match[0]);
    cursor = match.index + match[0].length;
  }
  pushText(answer.slice(cursor));
  return segments;
}

export function lawOfRef(ref: string): Law | undefined {
  return LAW_BY_ID.get(ref.split(":")[0] as LawId);
}

export function formatRef(ref: string): string {
  const [lawId, article] = ref.split(":");
  const short = LAW_BY_ID.get(lawId as LawId)?.short ?? lawId.toUpperCase();
  return `${short} art. ${article.replace(/^art-/, "")}`;
}
