/**
 * M-08 live journey — Student diagnostics entry (@journey @real).
 */
import { test, expect } from "@playwright/test";
import { journeyTimeout, openRoleShell, requireLiveApi } from "./helpers/journey";

test.describe("M-08 mode diagnostic journey @journey @real", () => {
  journeyTimeout();
  requireLiveApi();

  test("student diagnostics route renders authenticated content", async ({ page }) => {
    await openRoleShell(page, "student", "/student");
    await page.goto("/student/diagnostics");
    await expect(page.getByRole("main")).toBeVisible({ timeout: 20_000 });
    await expect(page.locator("body")).not.toContainText(/Something went wrong/i);

    await page.goto("/student");
    await expect(page.getByRole("main")).toBeVisible({ timeout: 15_000 });
  });
});
