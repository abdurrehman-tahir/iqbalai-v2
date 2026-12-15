/**
 * Shared real-Authentik helpers for @real / @journey Playwright specs.
 * Extracted from auth-real.spec.ts (T-247) so milestone journeys reuse one login path.
 */
import { expect, type Page } from "@playwright/test";

export const API_BASE = process.env.REAL_BACKEND_URL ?? "http://localhost:8000/api/v1";
export const E2E_SEED_PASSWORD =
  process.env.E2E_SEED_PASSWORD ?? "IqbalAI-E2E-Seed-Dev-Only-2026!";
/** Wall-clock budget for a full OIDC round-trip (authorize + 2 stages + callback). */
export const AUTH_FLOW_TIMEOUT_MS = 90_000;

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

/** Primary action inside Authentik's flow executor (identification / password). */
function authentikSubmit(page: Page) {
  return page.locator("ak-flow-executor").locator('button[type="submit"]').last();
}

/**
 * Run `action`; on failure, re-throw with URL + visible text for CI diagnosis.
 */
export async function failWithDiagnostics(
  page: Page,
  action: () => Promise<unknown>,
  context: string,
): Promise<void> {
  try {
    await action();
  } catch (err) {
    const url = page.url();
    const bodyText = await page
      .locator("body")
      .innerText()
      .then((text) => text.slice(0, 500).replace(/\s+/g, " ").trim())
      .catch(() => "<could not read body text>");
    const message = err instanceof Error ? err.message : String(err);
    throw new Error(
      `loginViaAuthentik: ${context}\n  stuck at: ${url}\n  visible text: "${bodyText}"\n  original error: ${message}`,
    );
  }
}

/**
 * Drive a real browser through Authentik's OIDC login form (ARCH §6.4).
 */
export async function loginViaAuthentik(
  page: Page,
  email: string,
  password: string = E2E_SEED_PASSWORD,
): Promise<void> {
  await page.goto("/login");
  const appOrigin = new URL(page.url()).origin;

  await page.getByRole("button", { name: /sign in/i }).click();

  await failWithDiagnostics(
    page,
    () => page.waitForURL(/\/(if\/flow|application\/o)\//, { timeout: AUTH_FLOW_TIMEOUT_MS }),
    "never left the app for Authentik's authorize/flow endpoint after clicking Sign in",
  );

  const uidField = page.locator('input[name="uidField"]');
  await uidField.waitFor({ state: "visible", timeout: AUTH_FLOW_TIMEOUT_MS });
  await uidField.fill(email);
  await authentikSubmit(page).click();

  const passwordField = page.locator('input[name="password"]');
  await passwordField.waitFor({ state: "visible", timeout: AUTH_FLOW_TIMEOUT_MS });
  await passwordField.click();
  await passwordField.pressSequentially(password, { delay: 20 });

  await failWithDiagnostics(
    page,
    async () => {
      await Promise.all([
        Promise.race([
          page.waitForURL(
            (url) =>
              url.origin === appOrigin || url.href.includes("/api/v1/auth/callback"),
            {
              timeout: AUTH_FLOW_TIMEOUT_MS,
              waitUntil: "commit",
            },
          ),
          page
            .locator(".pf-c-alert.pf-m-danger, [role='alert']")
            .first()
            .waitFor({ state: "visible", timeout: AUTH_FLOW_TIMEOUT_MS })
            .then(async () => {
              const alertText = await page
                .locator(".pf-c-alert.pf-m-danger, [role='alert']")
                .first()
                .innerText()
                .catch(() => "Authentik alert visible");
              throw new Error(`Authentik rejected the login: ${alertText}`);
            }),
        ]),
        authentikSubmit(page).click(),
      ]);

      if (new URL(page.url()).origin !== appOrigin) {
        await page.waitForURL((url) => url.origin === appOrigin, {
          timeout: AUTH_FLOW_TIMEOUT_MS,
          waitUntil: "commit",
        });
      }
    },
    "never returned to the app after submitting the password",
  );
}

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

/** Login + ToS accept helper used by milestone @journey specs. */
export async function loginAs(
  page: Page,
  role: SeedRole,
  password: string = E2E_SEED_PASSWORD,
): Promise<void> {
  await loginViaAuthentik(page, roleEmail(role), password);
  await acceptTosIfPresent(page);
}
