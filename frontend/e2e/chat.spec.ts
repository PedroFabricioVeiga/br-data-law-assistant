import { expect, test } from "@playwright/test";

const ANSWER = {
  answer: "O órgão deve responder em até 20 dias [lai:art-11], prorrogáveis por mais 10 [lai:art-11, § 2º].",
  refused: false,
  citations: [{ ref: "lai:art-11", source_url: "https://www.planalto.gov.br/l12527.htm#art11" }],
};

test("a question scoped with @LAI is sent with the filter and answered with citations", async ({ page }) => {
  let body: { question: string; laws: string[] | null } | undefined;
  await page.route("**/api/ask", async (route) => {
    body = route.request().postDataJSON();
    await route.fulfill({ json: ANSWER });
  });

  await page.goto("/");
  const input = page.getByRole("textbox", { name: "Pergunta" });
  await input.click();
  await input.pressSequentially("@");
  await page.getByText("@LAI").click();
  await input.pressSequentially("qual o prazo de resposta?");
  await input.press("Enter");

  const chip = page.getByRole("link", { name: "LAI art. 11, abrir no Planalto" }).first();
  await expect(chip).toBeVisible();
  await expect(chip).toHaveAttribute("href", ANSWER.citations[0].source_url);
  expect(body).toEqual({ question: "qual o prazo de resposta?", laws: ["lai"] });

  await chip.hover();
  await expect(page.getByText("Lei de Acesso à Informação").first()).toBeVisible();
});

test("clearing the conversation asks for confirmation and returns to the start", async ({ page }) => {
  await page.route("**/api/ask", (route) => route.fulfill({ json: ANSWER }));
  await page.goto("/");
  await page.getByText("Por quanto tempo o provedor de conexão deve guardar os registros?").click();
  await expect(page.getByText("Fontes")).toBeVisible();

  await page.getByRole("button", { name: "Limpar conversa" }).click();
  await page.getByRole("button", { name: "Limpar", exact: true }).click();
  await expect(page.getByRole("heading", { name: /Pergunte às leis de dados/ })).toBeVisible();
});
