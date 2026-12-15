/**
 * T-251 — Coordinator promote-to-next-session smoke (@smoke).
 *
 * Mocks auth + grade detail + promotion roster/create. Asserts the promote
 * flow submits an exclusion list and shows success.
 */

import { test, expect, type Page, type Route } from "@playwright/test";

const BASE_URL = process.env.E2E_BASE_URL ?? "http://localhost:3000";

function envelope<T>(data: T) {
  return JSON.stringify({ data, message: "ok" });
}

async function installMocks(page: Page) {
  await page.route(
    (url) => url.pathname.includes("/api/v1/"),
    async (route: Route) => {
      const request = route.request();
      const url = new URL(request.url());
      let path = url.pathname.replace("/api/v1", "");
      if (path.length > 1 && path.endsWith("/")) path = path.slice(0, -1);
      const method = request.method();

      if (method === "GET" && path === "/auth/me") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope({
            user_id: "coord-1",
            email: "coordinator@iqbalai.test",
            role: "coordinator",
            tenant_type: "school",
            school_id: "school-1",
            district_id: null,
          }),
        });
        return;
      }

      if (method === "GET" && path === "/users/me") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope({
            id: "coord-1",
            email: "coordinator@iqbalai.test",
            display_name: "Coord",
            role: "coordinator",
            school_id: "school-1",
          }),
        });
        return;
      }

      if (method === "GET" && path === "/grades/grade-9") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope({
            id: "grade-9",
            school_id: "school-1",
            name: "Grade 9",
            academic_session: "2025-2026",
            level_ordinal: 9,
            status: "active",
            promoted_from_grade_id: null,
          }),
        });
        return;
      }

      if (method === "GET" && path === "/grades/grade-9/sections") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope([{ id: "sec-a", name: "A", grade_id: "grade-9", status: "active" }]),
        });
        return;
      }

      if (method === "GET" && path === "/grades/grade-9/offerings") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope([]),
        });
        return;
      }

      if (method === "GET" && path === "/subjects") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope([]),
        });
        return;
      }

      if (method === "GET" && path === "/grades/grade-9/promotion-roster") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope([
            {
              student_user_id: "stu-1",
              display_name: "Alice",
              email: "alice@test.com",
              section_id: "sec-a",
            },
            {
              student_user_id: "stu-2",
              display_name: "Bob",
              email: "bob@test.com",
              section_id: "sec-a",
            },
          ]),
        });
        return;
      }

      if (method === "POST" && path === "/grades/grade-9/promotion-requests") {
        const body = request.postDataJSON() as {
          initiating_grade_id: string;
          exclusion_list: string[];
        };
        await route.fulfill({
          status: 201,
          contentType: "application/json",
          body: envelope({
            id: "req-1",
            school_id: "school-1",
            initiating_grade_id: body.initiating_grade_id,
            target_grade_id: null,
            initiated_by_user_id: "coord-1",
            approved_by_user_id: null,
            exclusion_list: body.exclusion_list,
            status: "pending_approval",
            requested_at: new Date().toISOString(),
            approved_at: null,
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

test.describe("@smoke promotion initiate", () => {
  test("coordinator submits promotion with held-back students", async ({ page }) => {
    await installMocks(page);
    await page.goto(`${BASE_URL}/coordinator/grades/grade-9`);
    await expect(page.getByTestId("promote-grade-button")).toBeVisible();
    await page.getByTestId("promote-grade-button").click();
    await expect(page.getByText("Alice")).toBeVisible();
    await page.getByLabel(/Alice/i).check();
    await page.getByRole("button", { name: /Submit for approval/i }).click();
    await expect(page.getByText(/Promotion request submitted/i)).toBeVisible();
  });
});
