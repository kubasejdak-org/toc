import { expect, test } from "@playwright/test";

test("an overdue task shows in Focus, and completing it removes the cue", async ({ page, request }) => {
  const title = `Pay rent ${Date.now()}`;
  const created = await request.post("/api/tasks", {
    data: { title, status: "backlog", due_date: "2020-01-01" },
  });
  expect(created.ok()).toBeTruthy();

  await page.goto("/focus");
  const row = page.getByRole("button", { name: new RegExp(title) });
  await expect(row).toContainText("Overdue");

  await row.click();
  await page.getByRole("combobox", { name: "Status" }).selectOption("done");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByRole("button", { name: new RegExp(title) })).toHaveCount(0);

  await page.goto("/tasks");
  await page.getByRole("button", { name: "Include completed tasks" }).click();
  const done = page.getByRole("button", { name: new RegExp(title) });
  await expect(done).toBeVisible();
  await expect(done).not.toContainText("Overdue");
});
