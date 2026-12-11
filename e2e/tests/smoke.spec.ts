import { expect, test } from "@playwright/test";

test("shell loads and reaches the backend", async ({ page }) => {
  await page.goto("/status");
  await expect(page.getByRole("heading", { name: "TOC" })).toBeVisible();
  await expect(page.getByTestId("backend-status")).toHaveText("Backend OK");
});
