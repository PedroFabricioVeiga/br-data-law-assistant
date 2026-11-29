import { defineConfig, devices } from "@playwright/test";

// The API is mocked per test (page.route), so no backend or API key is needed.
export default defineConfig({
  testDir: "./e2e",
  use: { baseURL: "http://localhost:4173" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: { command: "pnpm build && pnpm preview --port 4173 --strictPort", url: "http://localhost:4173", reuseExistingServer: !process.env.CI },
});
