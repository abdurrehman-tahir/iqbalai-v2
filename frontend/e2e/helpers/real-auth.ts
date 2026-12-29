/**
 * Shared in-house password login helpers for @real / @journey Playwright specs (M-24).
 */
import { expect, type Page } from "@playwright/test";

export const API_BASE = process.env.REAL_BACKEND_URL ?? "http://localhost:8000/api/v1";
export const E2E_SEED_PASSWORD =
  process.env.E2E_SEED_PASSWORD ?? "IqbalAI-E2E-Seed-Dev-Only-2026!";
export const AUTH_FLOW_TIMEOUT_MS = 60_000;

/** Seeded role emails + post-login dashboards (seed_dev + getPostLoginPath). */
export const ROLE_JOURNEYS = [
  { role: "platform_admin", email: "admin@iqbalai.dev", dashboardPath: "/admin" },
  {
    role: "district_admin",
    email: "district.admin@iqbalai.dev",
    dashboardPath: "/admin/district/schools",
  },
  { role: "school_admin", email: "school.admin@iqbalai.dev", dashboardPath: "/school/admin" },
  { role: "coordinator", email: "coordinator@iqbalai.dev", dashboardPath: "/coordinator" },
  { role: "teacher", email: "teacher@iqbalai.dev", dashboardPath: "/teacher" },
  { role: "student", email: "student@iqbalai.dev", dashboardPath: "/student" },
  { role: "parent", email: "parent@iqbalai.dev", dashboardPath: "/parent" },
  {
    role: "independent_teacher",
    email: "independent.teacher@iqbalai.dev",
    dashboardPath: "/independent/teacher",
  },
  {
    role: "independent_student",
    email: "independent.student@iqbalai.dev",
    dashboardPath: "/independent/student",
  },
] as const;

export type SeedRole = (typeof ROLE_JOURNEYS)[number]["role"];

export function roleEmail(role: SeedRole): string {
  const row = ROLE_JOURNEYS.find((r) => r.role === role);
  if (!row) throw new Error(`Unknown seed role: ${role}`);
  return row.email;
}

export async function apiReachable(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE}/health`);
    return res.ok;
  } catch {
    return false;
  }
}

/** In-app email/password login (POST /auth/login + session cookie). */
export async function loginViaPassword(
  page: Page,
  email: string,
  password: string = E2E_SEED_PASSWORD,
): Promise<void> {
  await page.goto(`/login?email=${encodeURIComponent(email)}`);
  await page.locator("#email").fill(email);
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: /sign in/i }).click();

  await page.waitForURL(
    (url) => !url.pathname.startsWith("/login"),
    { timeout: AUTH_FLOW_TIMEOUT_MS, waitUntil: "commit" },
  );
}

/** @deprecated Use loginViaPassword — kept for older spec imports. */
export const loginViaAuthentik = loginViaPassword;

/**
 * Accept the ToS gate if the callback redirected here on first login (T-242).
 */
export async function acceptTosIfPresent(page: Page): Promise<void> {
  if (!page.url().includes("tos_required=1")) return;

  const tosContent = page.locator('[role="dialog"] .overflow-y-auto');
  await tosContent.waitFor({ state: "visible", timeout: 15_000 });
  await tosContent.evaluate((el) => el.scrollTo(0, el.scrollHeight));

  const acceptButton = page.getByRole("button", { name: /accept/i });
  await expect(acceptButton).toBeEnabled({ timeout: 5_000 });
  await acceptButton.click();
}

export async function loginAs(
  page: Page,
  role: SeedRole,
  password: string = E2E_SEED_PASSWORD,
): Promise<void> {
  await loginViaPassword(page, roleEmail(role), password);
  await acceptTosIfPresent(page);
}