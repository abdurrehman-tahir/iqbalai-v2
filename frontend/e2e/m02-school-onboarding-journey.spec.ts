/**
 * M-02 live journey — Platform Admin creates a district (@journey @real).
 */
import { test, expect } from "@playwright/test";
import { journeyTimeout, openRoleShell, requireLiveApi, uniqueLabel } from "./helpers/journey";

test.describe("M-02 school onboarding journey @journey @real", () => {
  journeyTimeout();
  requireLiveApi();

  test("platform admin creates a district and school admin shell loads", async ({ page }) => {
    await openRoleShell(page, "platform_admin", "/admin/districts");

    const name = uniqueLabel("E2E District");
    await page.getByRole("button", { name: /add district/i }).click();
    await page.locator("#district-name").fill(name);
    await page.locator("#district-region").fill("Punjab");
    await page.getByRole("button", { name: /^create$/i }).click();
    await expect(page.getByRole("cell", { name, exact: true })).toBeVisible({ timeout: 15_000 });

    // Seeded school admin can open their shell (district/school already seeded).
    await page.context().clearCookies();
    await openRoleShell(page, "school_admin", "/school/admin");
    await expect(page.getByRole("heading").first()).toBeVisible();
  });
});
