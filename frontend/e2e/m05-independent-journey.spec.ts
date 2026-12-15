/**
 * M-05 live journey — Independent teacher shell + signup (@journey @real).
 */
import { test, expect } from "@playwright/test";
import {
  completeIndependentTeacherOnboardingIfNeeded,
  journeyTimeout,
  openRoleShell,
  requireLiveApi,
} from "./helpers/journey";

test.describe("M-05 independent journey @journey @real", () => {
  journeyTimeout();
  requireLiveApi();

  test("independent teacher reaches shell after onboarding", async ({ page }) => {
    await openRoleShell(page, "independent_teacher");
    await completeIndependentTeacherOnboardingIfNeeded(page);
    await page.goto("/independent/teacher");
    await expect(page.getByRole("main")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByRole("heading").first()).toBeVisible();
  });

  test("independent signup page is reachable without auth", async ({ page }) => {
    await page.goto("/independent/signup");
    await expect(
      page.getByRole("heading", { name: /independent account/i }),
    ).toBeVisible({ timeout: 15_000 });
    await expect(page.getByRole("button", { name: /create account/i })).toBeVisible();
  });
});
