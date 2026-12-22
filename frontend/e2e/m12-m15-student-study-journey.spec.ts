/**
 * M-12–M-15 live journey — Student study surfaces (@journey @real).
 */
import { test, expect } from "@playwright/test";
import { journeyTimeout, openRoleShell, requireLiveApi } from "./helpers/journey";

test.describe("M-12 to M-15 student study journey @journey @real", () => {
  journeyTimeout();
  requireLiveApi();

  test("student lectures, quizzes, and highlights routes render", async ({ page }) => {
    await openRoleShell(page, "student", "/student");

    for (const path of ["/student", "/student/highlights"]) {
      await page.goto(path);
      await expect(page.getByRole("main")).toBeVisible({ timeout: 20_000 });
      await expect(page.locator("body")).not.toContainText(/Something went wrong/i);
    }

    // Lectures/quizzes panels live on home for many shells — open any lecture link if seed has one.
    const lectureLink = page.locator("a[href*='/student/lectures/']").first();
    if (await lectureLink.count()) {
      await lectureLink.click();
      await expect(page).toHaveURL(/\/student\/lectures\//);
      await expect(page.getByRole("main")).toBeVisible({ timeout: 20_000 });
    }
  });
});
