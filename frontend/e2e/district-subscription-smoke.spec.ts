/**
 * T-264 — District Admin subscription Coming-soon smoke (@smoke).
 *
 * Read-only launch surface: no subscribe POST. Mocks stand in for T-263 reads.
 */

import { test, expect, type Page, type Route } from "@playwright/test";

const BASE_URL = process.env.E2E_BASE_URL ?? "http://localhost:3000";

function envelope<T>(data: T) {
  return JSON.stringify({ data, message: "ok" });
}

async function installDistrictAdminMocks(page: Page) {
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
            user_id: "da-1",
            id: "da-1",
            email: "district@iqbalai.test",
            display_name: "District Admin",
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
}

test.describe("District subscription @smoke @mock", () => {
  test("District Admin opens Subscription from nav and sees Coming soon", async ({
    page,
  }) => {
    await installDistrictAdminMocks(page);
    await page.context().addCookies([
      {
        name: "iqbalai_access",
        value: "e2e-token",
        url: BASE_URL,
      },
    ]);
    await page.goto(`${BASE_URL}/admin/district/schools`);

    const nav = page.getByRole("navigation", { name: "District admin navigation" });
    await expect(nav).toBeVisible({ timeout: 10_000 });
    await nav.getByRole("link", { name: "Subscription" }).click();
    await page.waitForURL("**/admin/district/subscription");
    await expect(page.getByRole("heading", { name: "Subscription" })).toBeVisible();
    await expect(page.getByText("District Basic")).toBeVisible();
    await expect(page.getByText("No subscription")).toBeVisible();

    await page.getByRole("button", { name: "Upgrade" }).click();
    await expect(page.getByText("Subscriptions coming soon")).toBeVisible();
    await page.getByRole("button", { name: "Close" }).last().click();
    await expect(page.getByText("Subscriptions coming soon")).toHaveCount(0);
  });
});
