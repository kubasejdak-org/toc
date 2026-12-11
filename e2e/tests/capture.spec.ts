import { expect, test } from "@playwright/test";

test("a capture is promoted into a note and a task", async ({ page }) => {
  const text = `Plan the trip ${Date.now()}`;
  await page.goto("/");
  await page.getByLabel("Capture a thought").fill(text);
  await page.getByRole("button", { name: "Capture", exact: true }).click();
  const row = page.getByRole("button", { name: new RegExp(text) });
  await expect(row).toBeVisible();

  await row.click();
  await page.getByLabel("Title").first().fill(`Trip notes ${text}`);
  await page.getByRole("button", { name: "Add another item" }).click();
  await page.getByLabel("Title").nth(1).fill("Book the hotel");
  await page.getByRole("button", { name: "Promote", exact: true }).click();

  await expect(page.getByRole("button", { name: new RegExp(`^Capture ${text}`) })).toHaveCount(0);
  await expect(page.getByRole("button", { name: new RegExp(`^Note Trip notes ${text}`) })).toBeVisible();
  await expect(page.getByRole("button", { name: /^Task Book the hotel/ }).first()).toBeVisible();
});

test("the scratchpad saves and shows its state", async ({ page }, testInfo) => {
  // One global document: parallel projects would legitimately conflict with each other.
  test.skip(testInfo.project.name !== "desktop");
  await page.goto("/scratchpad");
  await page.getByLabel("Scratchpad").fill(`note to self ${Date.now()}`);
  await expect(page.getByTestId("save-state")).toContainText("Saved");
  await page.reload();
  await expect(page.getByLabel("Scratchpad")).toHaveValue(/note to self/);
});
