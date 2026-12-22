/**
 * T-256 — School Admin graduation approve + student migrate-now smoke (@smoke).
 */

import { test, expect, type Page, type Route } from "@playwright/test";

const BASE_URL = process.env.E2E_BASE_URL ?? "http://localhost:3000";

function envelope<T>(data: T) {
  return JSON.stringify({ data, message: "ok" });
}

async function installAdminMocks(page: Page) {
  let pending = [
    {
      id: "gr-1",
      student_user_id: "stu-1",
      school_id: "school-1",
      requested_by_user_id: "coord-1",
      approved_by_user_id: null,
      status: "pending",
      requested_at: new Date().toISOString(),
      approved_at: null as string | null,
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
          body: envelope({ id: "school-1", name: "Test School", district_id: "d1" }),
        });
        return;
      }

      if (method === "GET" && path === "/school/admin/graduation/requests") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope(pending),
        });
        return;
      }

      if (method === "POST" && path === "/school/admin/graduation/requests/gr-1/approve") {
        pending = pending.map((r) =>
          r.id === "gr-1" ? { ...r, status: "approved", approved_at: new Date().toISOString() } : r
        );
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope(pending[0]),
        });
        return;
      }

      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope(null),
      });
    }
  );
}

async function installStudentMocks(page: Page) {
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
            user_id: "stu-1",
            id: "stu-1",
            email: "stu@iqbalai.test",
            display_name: "Student",
            role: "student",
            tenant_type: "school",
            school_id: "school-1",
          }),
        });
        return;
      }

      if (method === "GET" && path === "/students/me/onboarding") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope({
            state: "school_read_only",
            profile_basic_complete: true,
            mode_selected: true,
            ready_to_study: false,
            school_read_only: true,
            lecture_read_only: true,
            self_study_enabled: true,
            graduation_message: "You've graduated!",
            migration_scheduled_at: new Date().toISOString(),
            show_complete_profile_banner: false,
            exam_date_passed: false,
          }),
        });
        return;
      }

      if (method === "GET" && path === "/students/me/mode") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope({ active_mode: "self_study" }),
        });
        return;
      }

      if (method === "GET" && path === "/self-study/me/entry") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope({
            tenant_type: "school",
            locked_to_self_study: false,
            active_mode: "self_study",
            state: {
              last_goal_id: null,
              last_material_id: null,
              last_plan_view: null,
            },
            subscription_gate: {
              enforced: false,
              allowed: true,
              max_active_plans: null,
              max_monthly_uploads: null,
            },
            lecture_mode_redirect_to: null,
          }),
        });
        return;
      }

      if (path.includes("link") || path.includes("connections") || path.includes("parent")) {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope({
            pending: [],
            linked_parents: [],
            access_state: "UNLINKED",
            link_history: [],
          }),
        });
        return;
      }

      if (method === "POST" && path === "/students/me/graduation/migrate-now") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: envelope({
            is_graduated: true,
            school_read_only: false,
            migrated_out: true,
          }),
        });
        return;
      }

      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope([]),
      });
    }
  );
}

test.describe("Graduation admin approve @smoke", () => {
  test("School Admin can approve a pending graduation request", async ({ page }) => {
    await installAdminMocks(page);
    await page.addInitScript(() => {
      localStorage.setItem("iqbalai_access_token", "e2e-token");
    });
    await page.goto(`${BASE_URL}/school/admin/graduation`);
    await expect(page.getByTestId("graduation-approve-row-gr-1")).toBeVisible();
    await page.getByTestId("graduation-approve-gr-1").click();
    await expect(page.getByTestId("graduation-approve-row-gr-1")).toHaveCount(0);
  });
});

test.describe("Student migrate-now @smoke", () => {
  test("Graduated student can confirm migrate now", async ({ page }) => {
    await installStudentMocks(page);
    await page.addInitScript(() => {
      localStorage.setItem("iqbalai_access_token", "e2e-token");
    });
    await page.goto(`${BASE_URL}/student`);
    await expect(page.getByTestId("graduation-read-only-banner")).toBeVisible();
    await page.getByTestId("migrate-now-open").click();
    await page.getByTestId("migrate-now-confirm").click();
    await expect(page.getByText(/Migration complete/i)).toBeVisible();
  });
});
