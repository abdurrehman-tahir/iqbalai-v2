/**
 * M-01 / M-01a live journey — Platform Admin configures platform surfaces (@journey @real).
 */
import { test, expect } from "@playwright/test";
import { journeyTimeout, openRoleShell, requireLiveApi } from "./helpers/journey";

test.describe("M-01 platform setup journey @journey @real", () => {
  journeyTimeout();
  requireLiveApi();

  test("platform admin opens languages, personas, syllabi, tiers, and ToS", async ({ page }) => {
    await openRoleShell(page, "platform_admin", "/admin");

    for (const href of [
      "/admin/languages",
      "/admin/personas",
      "/admin/exam-syllabi",
      "/admin/subscription-tiers",
      "/admin/tos",
    ] as const) {
      await page.goto(href);
      await expect(page.getByRole("main")).toBeVisible({ timeout: 20_000 });
      await expect(page.getByRole("heading").first()).toBeVisible();
      await expect(page.locator("body")).not.toContainText(/Something went wrong/i);
    }
  });
});

test.describe("M-01a nav + ToS journey @journey @real", () => {
  journeyTimeout();
  requireLiveApi();

  test("each platform admin nav item reaches a page with real content", async ({ page }) => {
    await openRoleShell(page, "platform_admin", "/admin");

    const links = page.getByRole("navigation").getByRole("link");
    await expect(links.first()).toBeVisible({ timeout: 15_000 });
    const count = await links.count();
    expect(count).toBeGreaterThan(3);

    const hrefs: string[] = [];
    for (let i = 0; i < count; i++) {
      const href = await links.nth(i).getAttribute("href");
      if (href) hrefs.push(href);
    }

    for (const href of hrefs) {
      await page.goto(href);
      await expect(page.getByRole("main")).toBeVisible({ timeout: 15_000 });
      await expect(page.locator("body")).not.toContainText(/Something went wrong/i);
    }
  });
});
