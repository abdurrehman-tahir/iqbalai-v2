/**
 * M-09–M-11 live journey — Teacher lecture wizard entry (@journey @real).
 */
import { test, expect } from "@playwright/test";
import {
  completeTeacherOnboardingIfNeeded,
  journeyTimeout,
  openRoleShell,
  requireLiveApi,
} from "./helpers/journey";

test.describe("M-09 to M-11 lecture publish journey @journey @real", () => {
  journeyTimeout();
  requireLiveApi();

  test("teacher opens lecture wizard with live shell", async ({ page }) => {
    await openRoleShell(page, "teacher", "/teacher");
    await completeTeacherOnboardingIfNeeded(page);

    await page.goto("/teacher/lectures/new");
    await expect(page.getByRole("main")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByRole("heading").first()).toBeVisible();

    const wizardCue = page
      .getByRole("button", { name: /next|continue|generate|create/i })
      .or(page.getByText(/step|topic|subject|grade|lecture/i))
      .first();
    await expect(wizardCue).toBeVisible({ timeout: 20_000 });
  });
});
