/**
 * T-265 — School Admin subscription Coming-soon smoke (@smoke).
 *
 * Launch: district has no subscription, so Upgrade is visible.
 */

import { test, expect, type Page, type Route } from "@playwright/test";

const BASE_URL = process.env.E2E_BASE_URL ?? "http://localhost:3000";

function envelope<T>(data: T) {
  return JSON.stringify({ data, message: "ok" });
}

async function installSchoolAdminMocks(page: Page) {
  await page.route(
    (url) => url.pathname.includes("/api/v1/"),
    async (route: Route) => {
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
            id: "sa-1",
            email: "school@iqbalai.test",
            display_name: "School Admin",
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
          body: envelope({
            id: "sch-1",
            name: "Sample School",
            district_id: "dist-1",
          }),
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
}

test.describe("School subscription @smoke @mock", () => {
  test("School Admin opens Subscription from nav and sees Coming soon", async ({
    page,
  }) => {
    await installSchoolAdminMocks(page);
    await page.context().addCookies([
      {
        name: "iqbalai_access",
        value: "e2e-token",
        url: BASE_URL,
      },
    ]);
    await page.goto(`${BASE_URL}/school/admin`);

    const nav = page.getByRole("navigation", { name: "School admin navigation" });
    await expect(nav).toBeVisible({ timeout: 10_000 });
    await nav.getByRole("link", { name: "Subscription" }).click();
    await page.waitForURL("**/school/admin/subscription");
    await expect(page.getByRole("heading", { name: "Subscription" })).toBeVisible();
    await expect(page.getByText("School Basic")).toBeVisible();

    await page.getByRole("button", { name: "Upgrade" }).click();
    await expect(page.getByText("Subscriptions coming soon")).toBeVisible();
  });
});
