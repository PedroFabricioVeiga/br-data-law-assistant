import type { LawId } from "@/lib/chat";

export type Citation = { ref: string; source_url: string };
export type AskResult = { answer: string; refused: boolean; citations: Citation[] };

export class ApiError extends Error {}

export async function ask(question: string, laws: LawId[], signal?: AbortSignal): Promise<AskResult> {
  let response: Response;
  try {
    response = await fetch("/api/ask", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ question, laws: laws.length ? laws : null }),
      signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError("Não consegui falar com o servidor. Ele está rodando?");
  }
  if (!response.ok) {
    throw new ApiError(
      response.status === 422 ? "Essa pergunta não pôde ser processada." : `O servidor respondeu ${response.status}.`,
    );
  }
  return (await response.json()) as AskResult;
}
