/**
 * M-16 live journey — Teacher next-day review surface (@journey @real).
 */
import { test, expect } from "@playwright/test";
import {
  completeTeacherOnboardingIfNeeded,
  journeyTimeout,
  openRoleShell,
  requireLiveApi,
} from "./helpers/journey";

test.describe("M-16 next-day review journey @journey @real", () => {
  journeyTimeout();
  requireLiveApi();

  test("teacher opens Daily reviews from nav", async ({ page }) => {
    await openRoleShell(page, "teacher", "/teacher");
    await completeTeacherOnboardingIfNeeded(page);

    await page.goto("/teacher/reviews");
    await expect(page).toHaveURL(/\/teacher\/reviews/);
    await expect(page.getByRole("main").first()).toBeVisible({ timeout: 20_000 });
    await expect(page.getByRole("heading").first()).toBeVisible();
  });
});

test.describe("M-00 infra health @journey @real", () => {
  test("API health and login page are up", async ({ page }) => {
    const res = await fetch(
      `${process.env.REAL_BACKEND_URL ?? "http://localhost:8000/api/v1"}/health`,
    );
    expect(res.ok).toBeTruthy();
    await page.goto("/login");
    await expect(page.getByRole("button", { name: /sign in/i })).toBeVisible();
  });
});
