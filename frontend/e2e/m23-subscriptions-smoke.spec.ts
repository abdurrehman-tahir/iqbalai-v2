/**
 * T-267 — M-23 launch subscription smoke (@smoke).
 *
 * Mock suite: Platform Admin deprecates a tier; District Admin opens Coming soon;
 * School Admin sees Upgrade when the district has no subscription.
 * Real suite: create + deprecate against the composed API when tokens exist.
 */

import { test, expect, type Page } from "@playwright/test";
import { installPlatformAdminMocks } from "./helpers/mock-api";
import { SUBSCRIPTION_TIER_CREATE_FROM_UI } from "../src/lib/api/__tests__/fixtures/frontend-payloads";

const BASE_URL = process.env.E2E_BASE_URL ?? "http://localhost:3000";
const API_BASE = process.env.REAL_BACKEND_URL ?? "http://localhost:8000/api/v1";
const ADMIN_TOKEN = process.env.TEST_PLATFORM_ADMIN_TOKEN ?? "";

function envelope<T>(data: T) {
  return JSON.stringify({ data, message: "ok" });
}

async function seedCookie(page: Page) {
  await page.context().addCookies([
    { name: "iqbalai_access", value: "e2e-token", url: BASE_URL },
  ]);
}

test.describe("M-23 subscriptions @smoke @mock", () => {
  test("Platform Admin deprecates a tier", async ({ page }) => {
    const state = await installPlatformAdminMocks(page);
    state.tosAccepted = true;
    state.tiers.push({
      id: "tier-m23-1",
      name: "Launch District",
      slug: "launch-district",
      description: null,
      applies_to: "district",
      pricing_monthly_pkr: 5000,
      caps: {},
      is_active: true,
      created_at: "2026-01-01T00:00:00Z",
    });
    await seedCookie(page);
    await page.goto(`${BASE_URL}/admin/subscription-tiers`);
    await expect(page.getByText("Launch District")).toBeVisible({ timeout: 10_000 });
    await page.getByRole("button", { name: "Deprecate" }).click();
    await expect(page.getByText("Deprecate tier?")).toBeVisible();
    await page.getByRole("button", { name: "Deprecate" }).last().click();
    await expect(page.getByText("Deprecated")).toBeVisible({ timeout: 5_000 });
  });

  test("District Admin opens Coming soon", async ({ page }) => {
    await page.route(
      (url) => url.pathname.includes("/api/v1/"),
      async (route) => {
        const request = route.request();
        const url = new URL(request.url());
        let path = url.pathname.replace("/api/v1", "");
        if (path.length > 1 && path.endsWith("/")) path = path.slice(0, -1);
        const method = request.method();

        if (method === "GET" && (path === "/auth/me" || path === "/users/me")) {
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: envelope({
              user_id: "da-1",
              email: "district@iqbalai.test",
              role: "district_admin",
              tenant_type: "school",
              school_id: null,
              district_id: "dist-1",
            }),
          });
          return;
        }
        if (method === "GET" && path === "/admin/schools") {
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: envelope([]),
          });
          return;
        }
        if (method === "GET" && path === "/subscription-tiers") {
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: envelope([
              {
                id: "tier-d1",
                name: "District Basic",
                slug: "district-basic",
                description: null,
                applies_to: "district",
                pricing_monthly_pkr: 8000,
                caps: {},
                is_active: true,
                created_at: "2026-01-01T00:00:00Z",
              },
            ]),
          });
          return;
        }
        if (method === "GET" && path === "/subscriptions/me") {
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: envelope({
              status: "no_subscription",
              subscriber_type: "district",
              subscriber_id: "dist-1",
              upgrade_allowed: true,
              inherited_from_district: false,
            }),
          });
          return;
        }
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope([]),
        });
      },
    );
    await seedCookie(page);
    await page.goto(`${BASE_URL}/admin/district/schools`);
    await page
      .getByRole("navigation", { name: "District admin navigation" })
      .getByRole("link", { name: "Subscription" })
      .click();
    await page.waitForURL("**/admin/district/subscription");
    await page.getByRole("button", { name: "Upgrade" }).click();
    await expect(page.getByText("Subscriptions coming soon")).toBeVisible();
  });

  test("School Admin sees Upgrade when district has no subscription", async ({
    page,
  }) => {
    await page.route(
      (url) => url.pathname.includes("/api/v1/"),
      async (route) => {
        const request = route.request();
        const url = new URL(request.url());
        let path = url.pathname.replace("/api/v1", "");
        if (path.length > 1 && path.endsWith("/")) path = path.slice(0, -1);
        const method = request.method();

        if (method === "GET" && (path === "/auth/me" || path === "/users/me")) {
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: envelope({
              user_id: "sa-1",
              email: "school@iqbalai.test",
              role: "school_admin",
              tenant_type: "school",
              school_id: "sch-1",
              district_id: "dist-1",
            }),
          });
          return;
        }
        if (method === "GET" && path === "/school/admin/school") {
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: envelope({ id: "sch-1", name: "Sample School", district_id: "dist-1" }),
          });
          return;
        }
        if (method === "GET" && path === "/subscription-tiers") {
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: envelope([
              {
                id: "tier-s1",
                name: "School Basic",
                slug: "school-basic",
                description: null,
                applies_to: "school",
                pricing_monthly_pkr: 4000,
                caps: {},
                is_active: true,
                created_at: "2026-01-01T00:00:00Z",
              },
            ]),
          });
          return;
        }
        if (method === "GET" && path === "/subscriptions/me") {
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: envelope({
              status: "no_subscription",
              subscriber_type: "school",
              subscriber_id: "sch-1",
              upgrade_allowed: true,
              inherited_from_district: false,
            }),
          });
          return;
        }
        if (method === "POST" && path === "/subscriptions/upgrade") {
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: envelope({ coming_soon: true, upgrade_allowed: true }),
          });
          return;
        }
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope([]),
        });
      },
    );
    await seedCookie(page);
    await page.goto(`${BASE_URL}/school/admin`);
    await page
      .getByRole("navigation", { name: "School admin navigation" })
      .getByRole("link", { name: "Subscription" })
      .click();
    await page.waitForURL("**/school/admin/subscription");
    await expect(page.getByRole("button", { name: "Upgrade" })).toBeVisible();
    await page.getByRole("button", { name: "Upgrade" }).click();
    await expect(page.getByText("Subscriptions coming soon")).toBeVisible();
  });
});

async function apiReachable(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE}/health`);
    return res.ok;
  } catch {
    return false;
  }
}

test.describe("M-23 subscriptions — real backend @smoke @real", () => {
  test.beforeEach(async () => {
    test.skip(!(await apiReachable()), `API not reachable at ${API_BASE}`);
    test.skip(!ADMIN_TOKEN, "TEST_PLATFORM_ADMIN_TOKEN is required for @real M-23 tests");
  });

  test("Platform Admin creates and deprecates a tier; upgrade writes nothing", async ({
    request,
  }) => {
    const slug = `${SUBSCRIPTION_TIER_CREATE_FROM_UI.slug}-m23-${Date.now()}`;
    const created = await request.post(`${API_BASE}/admin/subscription-tiers`, {
      headers: {
        Cookie: `iqbalai_access=${ADMIN_TOKEN}`,
        "Content-Type": "application/json",
      },
      data: { ...SUBSCRIPTION_TIER_CREATE_FROM_UI, slug },
    });
    expect(created.status(), await created.text()).toBe(201);
    const createdBody = await created.json();
    const tierId = createdBody.data.id as string;

    const deprecated = await request.post(
      `${API_BASE}/admin/subscription-tiers/${tierId}/deprecate`,
      { headers: { Cookie: `iqbalai_access=${ADMIN_TOKEN}` } },
    );
    expect(deprecated.status(), await deprecated.text()).toBe(200);
    const deprecatedBody = await deprecated.json();
    expect(deprecatedBody.data.is_active).toBe(false);

    const upgrade = await request.post(`${API_BASE}/subscriptions/upgrade`, {
      headers: { Cookie: `iqbalai_access=${ADMIN_TOKEN}` },
    });
    // Platform Admin is not an Upgrade actor; scoped write stays forbidden.
    expect([403, 404]).toContain(upgrade.status());
  });
});
