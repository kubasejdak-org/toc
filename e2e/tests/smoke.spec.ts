import { expect, test } from "@playwright/test";

test("shell loads and reaches the backend", async ({ page }) => {
  await page.goto("/status");
  await expect(page.getByRole("heading", { name: "TOC" })).toBeVisible();
  await expect(page.getByTestId("backend-status")).toHaveText("Backend OK");
});

test("the theme can be chosen and the version opens the changelog", async ({ page }) => {
  await page.goto("/status");
  await page.getByRole("button", { name: "Theme" }).filter({ visible: true }).first().click();
  await page.getByRole("menuitemradio", { name: "Dark" }).click();
  await expect(page.locator("html")).toHaveClass(/dark/);

  await page
    .getByRole("button", { name: /show what.s new/i })
    .filter({ visible: true })
    .first()
    .click();
  await expect(page.getByRole("heading", { name: "What's new" })).toBeVisible();
  await expect(page.getByText("Changes since the latest release.")).toBeVisible();
});
