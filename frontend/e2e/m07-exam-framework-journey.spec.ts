/**
 * M-07 live journey — Platform Admin exam frameworks UI (@journey @real).
 */
import { test, expect } from "@playwright/test";
import { journeyTimeout, openRoleShell, requireLiveApi, uniqueLabel } from "./helpers/journey";

test.describe("M-07 exam framework journey @journey @real", () => {
  journeyTimeout();
  requireLiveApi();

  test("platform admin opens frameworks list (create affordance present)", async ({ page }) => {
    await openRoleShell(page, "platform_admin", "/admin/exam-frameworks");
    await expect(page.getByRole("main")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByRole("heading").first()).toBeVisible();

    const add = page.getByRole("button", { name: /add|create|new/i }).first();
    await expect(add).toBeVisible({ timeout: 15_000 });
    await add.click();

    // Modal / form appears — fill name if the create form is interactive.
    const name = uniqueLabel("E2E Framework");
    const nameInput = page.locator("#framework-name, input[name='name'], #name").first();
    if (await nameInput.count()) {
      await nameInput.waitFor({ state: "visible", timeout: 10_000 });
      await nameInput.fill(name);
      const submit = page.getByRole("button", { name: /^(create|save|add)$/i }).last();
      await submit.click();
      // Either list shows the name, or we stay on a detail/draft URL without crashing.
      await expect(page.locator("body")).not.toContainText(/Something went wrong/i);
      const listed = page.getByText(name).first();
      if (await listed.count()) {
        await expect(listed).toBeVisible({ timeout: 15_000 });
      }
    }
  });
});
