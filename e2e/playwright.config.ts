import { defineConfig, devices } from "@playwright/test";

const root = new URL("..", import.meta.url).pathname;

export default defineConfig({
  testDir: "./tests",
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: { baseURL: "http://localhost:5173", trace: "retain-on-failure" },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "mobile", use: { ...devices["Pixel 7"] } },
  ],
  webServer: [
    {
      // Development bypass is acceptable here: test environment only, never production.
      command: "uv run uvicorn toc.main:app_factory --factory --port 8000",
      cwd: `${root}backend`,
      url: "http://localhost:8000/api/health",
      env: { TOC_ENV: "test", TOC_DEV_AUTH_BYPASS: "true", TOC_WORKSPACE_DIR: `${root}e2e/test-results/workspace` },
      reuseExistingServer: !process.env.CI,
      ignoreHTTPSErrors: true,
    },
    {
      command: "npm run dev",
      cwd: `${root}frontend`,
      url: "http://localhost:5173",
      reuseExistingServer: !process.env.CI,
    },
  ],
});
