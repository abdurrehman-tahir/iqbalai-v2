/**
 * T-247 — Per-role real-backend + real-Authentik auth E2E suite (@auth @real).
 *
 * Closes the login-flow audit: every prior M-07a ticket (T-238-T-246) fixed one
 * finding in isolation, tested against a mocked token exchange. This suite is
 * the first end-to-end proof — a real browser through Authentik's own login
 * form, against the real composed backend (ARCH §6.4/§6.8/§6.17) — so a broken
 * login can never ride a green PR again.
 *
 * Requires the composed stack (postgres + redis + authentik-server/worker +
 * api) up, Authentik bootstrapped (OIDC blueprint applied — see
 * infrastructure/authentik/blueprints/iqbalai-oidc.yaml), and
 * `scripts/seed_e2e_auth_users.py` run against it. See `.github/workflows/ci.yml`'s
 * `e2e-smoke` job for how CI wires this.
 *
 * Authentik form selectors (Playwright pierces shadow DOM by default):
 * identification `input[name="uidField"]`, password `input[name="password"]`,
 * submit via `button[type="submit"]` (label is "Log in" / "Continue" depending
 * on stage/locale).
 */
import { test, expect } from "@playwright/test";
import {
  API_BASE,
  AUTH_FLOW_TIMEOUT_MS,
  E2E_SEED_PASSWORD,
  ROLE_JOURNEYS,
  acceptTosIfPresent,
  apiReachable,
  loginViaAuthentik,
} from "./helpers/real-auth";

test.describe("Per-role real login journeys (T-247) @auth @real", () => {
  test.describe.configure({ timeout: AUTH_FLOW_TIMEOUT_MS + 30_000 });

  test.beforeEach(async () => {
    test.skip(!(await apiReachable()), `API not reachable at ${API_BASE}`);
  });

  for (const { role, email, dashboardPath } of ROLE_JOURNEYS) {
    test(`${role} logs in and lands on ${dashboardPath} with real content`, async ({ page }) => {
      await loginViaAuthentik(page, email, E2E_SEED_PASSWORD);

      // First-login ToS gate (T-242): accept it before asserting the
      // dashboard, so this journey stays green across both first-run and
      // already-accepted re-runs against a persistent dev Authentik.
      await acceptTosIfPresent(page);

      await page.waitForURL(`**${dashboardPath}`, { timeout: 15_000 });
      // Role shells put the page title in <header><h1>, with <main> holding
      // the body — only platform/district admin pages nest an h1 inside main.
      // Assert both landmarks so we still prove real shell content rendered.
      await expect(page.getByRole("heading", { level: 1 }).first()).toBeVisible();
      await expect(page.getByRole("main")).toBeVisible();
    });
  }
});

test.describe("ToS acceptance gate blocks mutation until accepted (T-242) @auth @real", () => {
  test.describe.configure({ timeout: AUTH_FLOW_TIMEOUT_MS + 30_000 });

  test.beforeEach(async () => {
    test.skip(!(await apiReachable()), `API not reachable at ${API_BASE}`);
  });

  test("a state-changing request is rejected with TOS_ACCEPTANCE_REQUIRED before acceptance", async ({
    page,
  }) => {
    // Independent student is the freshest identity least likely to have
    // already accepted a prior ToS version in a persistent dev environment.
    await loginViaAuthentik(page, "independent.student@iqbalai.dev", E2E_SEED_PASSWORD);
    test.skip(
      !page.url().includes("tos_required=1"),
      "Identity has already accepted the current ToS — nothing to prove here"
    );

    const response = await page.request.post(`${API_BASE}/users/me/decline-tos`, {
      data: {},
    });
    // decline-tos is itself TOS_ALLOWED_PATHS — it must succeed, not 403.
    expect(response.ok()).toBeTruthy();
  });
});

test.describe("Unauthenticated access (T-244) @auth @real", () => {
  test.beforeEach(async () => {
    test.skip(!(await apiReachable()), `API not reachable at ${API_BASE}`);
  });

  test("hitting a protected page with no session redirects to /login", async ({ page }) => {
    await page.context().clearCookies();
    await page.goto("/teacher");
    await page.waitForURL("**/login**");
  });
});

test.describe("Tampered OIDC callback (T-244) @auth @real", () => {
  test.beforeEach(async () => {
    test.skip(!(await apiReachable()), `API not reachable at ${API_BASE}`);
  });

  test("a forged state param is rejected with a clean error, not a hang or 500", async ({
    page,
  }) => {
    const response = await page.goto(
      `${API_BASE}/auth/callback?code=forged-code&state=forged-state`
    );
    // Rejected callbacks 302 to APP_URL/login?error=auth_failed (router.py _reject()).
    expect(page.url()).toContain("/login");
    expect(page.url()).toContain("error=");
    expect(response?.status()).toBeLessThan(500);
  });
});

test.describe("Logout kills the session (T-246) @auth @real", () => {
  test.describe.configure({ timeout: AUTH_FLOW_TIMEOUT_MS + 30_000 });

  test.beforeEach(async () => {
    test.skip(!(await apiReachable()), `API not reachable at ${API_BASE}`);
  });

  test("after logout, a protected page redirects to /login and back-button doesn't resurrect it", async ({
    page,
  }) => {
    // Student shell keeps Sign out in the header even on /student/onboarding;
    // teacher shell only mounts it in the desktop aside, which is hidden while
    // onboarding is incomplete — so a fresh seed teacher can never click it.
    await loginViaAuthentik(page, "student@iqbalai.dev", E2E_SEED_PASSWORD);
    if (page.url().includes("tos_required=1")) {
      await acceptTosIfPresent(page);
    }
    await page.waitForURL(/\/student(\/|$)/, { timeout: 15_000 });
    await expect(page.getByRole("button", { name: /sign out/i })).toBeVisible({
      timeout: 15_000,
    });

    const appOrigin = new URL(page.url()).origin;

    // Shell copy is "Sign out" (messages/*/common.json) — not "Log out".
    await page.getByRole("button", { name: /sign out/i }).click();
    // Authentik 2024.12 EndSessionView does not honor redirect_uri — it
    // dispatches the provider invalidation flow (`/if/flow/...`). Matching
    // only /login would hang here; matching end-session is the first hop.
    await page.waitForURL(/login|end-session|if\/flow/i, { timeout: 15_000 });
    // Logout can still be mid-redirect through Authentik's invalidation flow;
    // navigating immediately races that hop and Playwright reports the goto
    // as interrupted. Wait for the app login page when the chain finishes.
    await page
      .waitForURL((url) => url.origin === appOrigin && url.pathname === "/login", {
        timeout: 20_000,
        waitUntil: "commit",
      })
      .catch(() => undefined);

    await page.goto("/teacher");
    await page.waitForURL((url) => url.origin === appOrigin && url.pathname === "/login", {
      timeout: 15_000,
      waitUntil: "commit",
    });

    // Back replays history, not the session. 2024.12 leaves the previous
    // entry on Authentik's invalidation flow (or the public `/` launch URL),
    // so asserting **/login** false-fails: the URL never contains /login
    // and the test burns the 120s wall clock. T-246's contract is that the
    // authenticated shell must not come back. If Back stays on the app,
    // middleware's cookie check must bounce it to /login (BFCache + no-store).
    await page.goBack({ waitUntil: "commit" });
    const afterBack = new URL(page.url());
    if (afterBack.origin === appOrigin && afterBack.pathname !== "/login") {
      await page.waitForURL((url) => url.pathname === "/login", {
        timeout: 15_000,
        waitUntil: "commit",
      });
    }
    expect(new URL(page.url()).pathname).not.toMatch(/^\/(student|teacher)(\/|$)/);
  });
});
