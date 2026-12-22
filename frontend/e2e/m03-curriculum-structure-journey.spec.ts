/**
 * M-03 live journey — Coordinator subjects + grade structure (@journey @real).
 */
import { test, expect } from "@playwright/test";
import { journeyTimeout, openRoleShell, requireLiveApi, uniqueLabel } from "./helpers/journey";

test.describe("M-03 curriculum structure journey @journey @real", () => {
  journeyTimeout();
  requireLiveApi();

  test("coordinator opens subjects and creates one", async ({ page }) => {
    await openRoleShell(page, "coordinator", "/coordinator/subjects");

    const name = uniqueLabel("E2E Subject");
    const add = page.getByRole("button", { name: /add subject/i }).first();
    await expect(add).toBeVisible({ timeout: 15_000 });
    await add.click();

    const nameInput = page.locator("#subject-name, input[name='name']").first();
    await nameInput.waitFor({ state: "visible", timeout: 10_000 });
    await nameInput.fill(name);

    const language = page.locator("#subject-language, select[name='language']").first();
    if (await language.count()) {
      await language.selectOption("en").catch(async () => {
        await language.selectOption({ index: 1 });
      });
    }

    await page.getByRole("button", { name: /^(create|save|add)$/i }).last().click();
    await expect(page.getByText(name).first()).toBeVisible({ timeout: 20_000 });
  });

  test("coordinator grades page renders live structure", async ({ page }) => {
    await openRoleShell(page, "coordinator", "/coordinator/grades");
    await expect(page.getByRole("main")).toBeVisible();
    await expect(page.getByRole("heading").first()).toBeVisible();
  });
});
