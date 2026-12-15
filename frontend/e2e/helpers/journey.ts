/**
 * Shared helpers for live @journey @real milestone demos.
 */
import { test, expect, type Page } from "@playwright/test";
import {
  API_BASE,
  AUTH_FLOW_TIMEOUT_MS,
  apiReachable,
  loginAs,
  type SeedRole,
} from "./real-auth";

export { API_BASE, AUTH_FLOW_TIMEOUT_MS, loginAs };
export type { SeedRole };

/** Skip the whole describe when the composed API is down. */
export function requireLiveApi(): void {
  test.beforeEach(async () => {
    test.skip(!(await apiReachable()), `API not reachable at ${API_BASE}`);
  });
}

export function journeyTimeout(): void {
  test.describe.configure({ timeout: AUTH_FLOW_TIMEOUT_MS + 90_000 });
}

/** Login and land on a role dashboard with visible shell content. */
export async function openRoleShell(page: Page, role: SeedRole, pathHint?: string): Promise<void> {
  await loginAs(page, role);
  if (pathHint) {
    await page.goto(pathHint);
  }
  await expect(page.getByRole("main")).toBeVisible({ timeout: 20_000 });
}

/** Unique suffix so create journeys don't collide across runs. */
export function uniqueLabel(prefix: string): string {
  return `${prefix} ${Date.now()}`;
}

/**
 * Seed teachers often land on /teacher/onboarding until profile is complete.
 * Fill the minimum required fields when the gate is present.
 */
export async function completeTeacherOnboardingIfNeeded(page: Page): Promise<void> {
  // Gate may soft-redirect after first paint — wait briefly for either shell or form.
  const nameField = page.locator("#name");
  try {
    await Promise.race([
      page.waitForURL(/\/teacher\/onboarding/, { timeout: 5_000 }),
      nameField.waitFor({ state: "visible", timeout: 5_000 }),
      page.getByRole("navigation").first().waitFor({ state: "visible", timeout: 5_000 }),
    ]);
  } catch {
    // Stay on whatever page we have; if it's not onboarding, no-op below.
  }
  if (!page.url().includes("/onboarding")) return;

  await nameField.waitFor({ state: "visible", timeout: 20_000 });
  await nameField.fill("E2E Teacher");
  const firstSubject = page.locator('fieldset input[type="checkbox"]').first();
  if (await firstSubject.count()) {
    await firstSubject.check();
  }
  await page.getByRole("button", { name: /save profile|save and continue|continue/i }).click();
  await page.waitForURL((url) => !url.pathname.includes("/onboarding"), {
    timeout: 30_000,
    waitUntil: "commit",
  });
}

/** Independent teacher onboarding gate (same idea, independent paths). */
export async function completeIndependentTeacherOnboardingIfNeeded(
  page: Page,
): Promise<void> {
  const nameField = page.locator("#name");
  try {
    await Promise.race([
      page.waitForURL(/\/independent\/teacher\/onboarding/, { timeout: 5_000 }),
      nameField.waitFor({ state: "visible", timeout: 5_000 }),
      page.getByRole("main").first().waitFor({ state: "visible", timeout: 5_000 }),
    ]);
  } catch {
    // no-op
  }
  if (!page.url().includes("/onboarding")) return;

  await nameField.waitFor({ state: "visible", timeout: 20_000 });
  await nameField.fill("E2E Independent Teacher");
  await page.getByRole("button", { name: /save profile|save and continue|continue/i }).click();
  await page.waitForURL((url) => !url.pathname.includes("/onboarding"), {
    timeout: 30_000,
    waitUntil: "commit",
  });
}
