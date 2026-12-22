/**
 * M-04 live journey — Teacher library surfaces (@journey @real).
 */
import { test, expect } from "@playwright/test";
import {
  completeTeacherOnboardingIfNeeded,
  journeyTimeout,
  openRoleShell,
  requireLiveApi,
} from "./helpers/journey";

test.describe("M-04 teacher library journey @journey @real", () => {
  journeyTimeout();
  requireLiveApi();

  test("teacher opens library browse and reference upload", async ({ page }) => {
    await openRoleShell(page, "teacher", "/teacher");
    await completeTeacherOnboardingIfNeeded(page);

    await page.goto("/teacher/library");
    await expect(page.getByRole("main")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByRole("heading").first()).toBeVisible();

    await page.goto("/teacher/library/reference/upload");
    await expect(page.locator("#reference-title")).toBeVisible({ timeout: 20_000 });
    await expect(page.locator("#reference-file")).toBeVisible();
  });
});
