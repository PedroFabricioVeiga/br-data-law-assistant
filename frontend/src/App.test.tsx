import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const ANSWER = {
  answer: "Sim, o titular pode pedir a eliminação [lgpd:art-18].",
  refused: false,
  citations: [{ ref: "lgpd:art-18", source_url: "https://planalto.gov.br/l13709.htm#art18" }],
};
const REFUSAL = { answer: "Não encontrei base nas leis consultadas.", refused: true, citations: [] };

function mockFetch(...responses: Array<{ status?: number; body?: unknown }>) {
  const fn = vi.fn();
  for (const r of responses) {
    fn.mockResolvedValueOnce(new Response(JSON.stringify(r.body ?? {}), { status: r.status ?? 200 }));
  }
  vi.stubGlobal("fetch", fn);
  return fn;
}

afterEach(() => vi.unstubAllGlobals());

describe("App", () => {
  it("asks an example question scoped to its law and renders citation chips", async () => {
    const fetchMock = mockFetch({ body: ANSWER });
    render(<App />);
    await userEvent.click(screen.getByText("Posso pedir para uma empresa apagar meus dados pessoais?"));

    const chips = await screen.findAllByRole("link", { name: /LGPD art\. 18, abrir no Planalto/ });
    expect(chips[0]).toHaveAttribute("href", "https://planalto.gov.br/l13709.htm#art18");
    expect(screen.getByText("Fontes")).toBeInTheDocument();
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/ask");
    expect(JSON.parse(init.body)).toEqual({ question: "Posso pedir para uma empresa apagar meus dados pessoais?", laws: ["lgpd"] });
  });

  it("shows a refusal card instead of an answer", async () => {
    mockFetch({ body: REFUSAL });
    render(<App />);
    await userEvent.click(screen.getByText("O que é dado pessoal sensível?"));
    expect(await screen.findByText("Prefiro não inventar")).toBeInTheDocument();
    expect(screen.queryByText("Fontes")).not.toBeInTheDocument();
  });

  it("reports server errors and retries the same question", async () => {
    const fetchMock = mockFetch({ status: 500 }, { body: ANSWER });
    render(<App />);
    await userEvent.click(screen.getByText("O que é dado pessoal sensível?"));
    expect(await screen.findByRole("alert")).toHaveTextContent("O servidor respondeu 500.");

    await userEvent.click(screen.getByRole("button", { name: "Tentar de novo" }));
    await waitFor(() => expect(screen.getAllByRole("link", { name: /LGPD art\. 18/ }).length).toBeGreaterThan(0));
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(JSON.parse(fetchMock.mock.calls[1][1].body).question).toBe("O que é dado pessoal sensível?");
  });
});
