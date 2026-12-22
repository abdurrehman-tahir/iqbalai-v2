/**
 * T-252 — School Admin promotion approval smoke (@smoke).
 */

import { test, expect, type Page, type Route } from "@playwright/test";

const BASE_URL = process.env.E2E_BASE_URL ?? "http://localhost:3000";

function envelope<T>(data: T) {
  return JSON.stringify({ data, message: "ok" });
}

async function installMocks(page: Page) {
  let pending = [
    {
      id: "req-1",
      school_id: "school-1",
      initiating_grade_id: "grade-9",
      target_grade_id: null,
      initiated_by_user_id: "coord-1",
      approved_by_user_id: null,
      exclusion_list: ["stu-1"],
      status: "pending_approval",
      requested_at: new Date().toISOString(),
      approved_at: null,
      executed_at: null,
      rejection_reason: null,
      failure_reason: null,
      retry_count: 0,
    },
  ];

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
            user_id: "admin-1",
            id: "admin-1",
            email: "admin@iqbalai.test",
            display_name: "Admin",
            role: "school_admin",
            tenant_type: "school",
            school_id: "school-1",
            district_id: null,
          }),
        });
        return;
      }

      if (method === "GET" && path === "/school/admin/my-school") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope({ id: "school-1", name: "Demo School" }),
        });
        return;
      }

      if (method === "GET" && path === "/promotion-requests") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope(pending),
        });
        return;
      }

      if (method === "POST" && path === "/promotion-requests/req-1/approve") {
        pending = [];
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope({
            id: "req-1",
            school_id: "school-1",
            initiating_grade_id: "grade-9",
            status: "approved",
            exclusion_list: ["stu-1"],
            initiated_by_user_id: "coord-1",
            approved_by_user_id: "admin-1",
            target_grade_id: null,
            requested_at: new Date().toISOString(),
            approved_at: new Date().toISOString(),
            executed_at: null,
            rejection_reason: null,
            failure_reason: null,
            retry_count: 0,
          }),
        });
        return;
      }

      await route.fulfill({
        status: 404,
        contentType: "application/json",
        body: JSON.stringify({ error: { code: "NOT_FOUND", message: path } }),
      });
    }
  );
}

test.describe("@smoke promotion approve", () => {
  test("school admin approves a pending promotion", async ({ page }) => {
    await installMocks(page);
    await page.goto(`${BASE_URL}/school/admin/promotions`);
    await expect(page.getByTestId("promotion-row-req-1")).toBeVisible();
    await page.getByTestId("approve-req-1").click();
    await expect(page.getByText(/No pending promotions/i)).toBeVisible();
  });
});
