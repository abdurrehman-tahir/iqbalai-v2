/**
 * T-259 — M-22 promotion journey against the composed backend (@journey @real).
 *
 * Coordinator creates a grade + enrollments, initiates with an exclusion list;
 * School Admin approves; Celery execute lands a next-session grade with
 * `promoted_from_grade_id`. Final-grade → SCHOOL_READ_ONLY remains covered by
 * backend cascade unit tests (CI compose may not seed Grade 12 cohorts).
 *
 * Requires the same stack as auth-real.spec.ts plus `celery-worker` (CI brings
 * it up for @real). Skips cleanly when the API is unreachable.
 */
import { test, expect, type APIRequestContext, type Page } from "@playwright/test";

const API_BASE = process.env.REAL_BACKEND_URL ?? "http://localhost:8000/api/v1";
const E2E_SEED_PASSWORD = process.env.E2E_SEED_PASSWORD ?? "IqbalAI-E2E-Seed-Dev-Only-2026!";
const AUTH_FLOW_TIMEOUT_MS = 90_000;
const EXECUTE_POLL_MS = 90_000;

async function apiReachable(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE}/health`);
    return res.ok;
  } catch {
    return false;
  }
}

function authentikSubmit(page: Page) {
  return page.locator("ak-flow-executor").locator('button[type="submit"]').last();
}

async function loginViaAuthentik(page: Page, email: string, password: string): Promise<void> {
  await page.goto("/login");
  const appOrigin = new URL(page.url()).origin;

  await page.getByRole("button", { name: /sign in/i }).click();
  await page.waitForURL(/\/(if\/flow|application\/o)\//, { timeout: AUTH_FLOW_TIMEOUT_MS });

  const uidField = page.locator('input[name="uidField"]');
  await uidField.waitFor({ state: "visible", timeout: AUTH_FLOW_TIMEOUT_MS });
  await uidField.fill(email);
  await authentikSubmit(page).click();

  const passwordField = page.locator('input[name="password"]');
  await passwordField.waitFor({ state: "visible", timeout: AUTH_FLOW_TIMEOUT_MS });
  await passwordField.fill(password);
  await authentikSubmit(page).click();

  await page.waitForURL(
    (url) => url.origin === appOrigin && !url.pathname.startsWith("/login"),
    { timeout: AUTH_FLOW_TIMEOUT_MS },
  );
}

async function apiJson(
  request: APIRequestContext,
  method: "GET" | "POST",
  path: string,
  data?: unknown,
): Promise<{ status: number; body: Record<string, unknown> }> {
  const response = await request.fetch(`${API_BASE}${path}`, {
    method,
    data,
    headers: data ? { "Content-Type": "application/json" } : undefined,
  });
  const text = await response.text();
  let body: Record<string, unknown> = {};
  try {
    body = JSON.parse(text) as Record<string, unknown>;
  } catch {
    body = { raw: text };
  }
  return { status: response.status(), body };
}

test.describe("M-22 promotion journey @journey @real @smoke", () => {
  test.describe.configure({ timeout: AUTH_FLOW_TIMEOUT_MS + EXECUTE_POLL_MS + 60_000 });

  test.beforeEach(async () => {
    test.skip(!(await apiReachable()), `API not reachable at ${API_BASE}`);
  });

  test("coordinator initiates → school admin approves → next grade has promoted_from", async ({
    page,
  }) => {
    const stamp = Date.now();
    const gradeName = `Grade 9`; // within DEMO_COORDINATOR_SCOPE
    const heldBackEmail = `heldback-${stamp}@iqbalai.dev`;
    const promoteEmail = `promote-${stamp}@iqbalai.dev`;

    // --- Coordinator: set up grade + roster, initiate promotion ---
    await loginViaAuthentik(page, "coordinator@iqbalai.dev", E2E_SEED_PASSWORD);
    const coordApi = page.request;

    const gradesList = await apiJson(coordApi, "GET", "/grades");
    expect(gradesList.status, JSON.stringify(gradesList.body)).toBe(200);
    const existing = ((gradesList.body.data as { id: string; name: string }[]) ?? []).find(
      (g) => g.name === gradeName,
    );

    let gradeId = existing?.id;
    if (!gradeId) {
      const created = await apiJson(coordApi, "POST", "/grades", { name: gradeName });
      expect(created.status, JSON.stringify(created.body)).toBe(201);
      gradeId = (created.body.data as { id: string }).id;
    }
    expect(gradeId).toBeTruthy();

    const enrollHeld = await apiJson(coordApi, "POST", `/grades/${gradeId}/enrollments`, {
      display_name: "Held Back Student",
      email: heldBackEmail,
    });
    expect(enrollHeld.status, JSON.stringify(enrollHeld.body)).toBe(201);
    const heldBackId = (enrollHeld.body.data as { student_user_id: string }).student_user_id;

    const enrollPromote = await apiJson(coordApi, "POST", `/grades/${gradeId}/enrollments`, {
      display_name: "Promoted Student",
      email: promoteEmail,
    });
    expect(enrollPromote.status, JSON.stringify(enrollPromote.body)).toBe(201);

    // Drop any stale pending request for this grade (re-runs).
    const pendingList = await apiJson(
      coordApi,
      "GET",
      "/promotion-requests?status=pending_approval",
    );
    // Coordinator cannot list admin queue — ignore 403; create may conflict.
    void pendingList;

    const initiated = await apiJson(coordApi, "POST", `/grades/${gradeId}/promotion-requests`, {
      initiating_grade_id: gradeId,
      exclusion_list: [heldBackId],
    });
    // 201 fresh, or 409 if a prior pending exists — surface either for diagnosis.
    expect(
      [201, 409].includes(initiated.status),
      JSON.stringify(initiated.body),
    ).toBe(true);

    let requestId: string | undefined;
    if (initiated.status === 201) {
      requestId = (initiated.body.data as { id: string }).id;
    } else {
      // Fetch via get after listing isn't available to coord — re-get grade roster path
      // by creating is blocked; school admin list will find it.
      requestId = undefined;
    }

    // --- School Admin: approve ---
    await page.context().clearCookies();
    await loginViaAuthentik(page, "school.admin@iqbalai.dev", E2E_SEED_PASSWORD);
    const adminApi = page.request;

    const queue = await apiJson(adminApi, "GET", "/promotion-requests?status=pending_approval");
    expect(queue.status, JSON.stringify(queue.body)).toBe(200);
    const rows = (queue.body.data as { id: string; initiating_grade_id: string }[]) ?? [];
    const pending = rows.find((r) => r.initiating_grade_id === gradeId) ?? rows[0];
    expect(pending, "expected a pending promotion for the grade").toBeTruthy();
    requestId = pending.id;

    const approved = await apiJson(adminApi, "POST", `/promotion-requests/${requestId}/approve`);
    expect(approved.status, JSON.stringify(approved.body)).toBe(200);
    expect((approved.body.data as { status: string }).status).toBe("approved");

    // --- Poll until Celery execute finishes ---
    const deadline = Date.now() + EXECUTE_POLL_MS;
    let finalStatus = "approved";
    let targetGradeId: string | null = null;
    while (Date.now() < deadline) {
      const got = await apiJson(adminApi, "GET", `/promotion-requests/${requestId}`);
      if (got.status === 200) {
        const data = got.body.data as {
          status: string;
          target_grade_id: string | null;
        };
        finalStatus = data.status;
        targetGradeId = data.target_grade_id;
        if (finalStatus === "executed" || finalStatus === "failed") break;
      }
      await page.waitForTimeout(2000);
    }
    expect(
      finalStatus,
      "Celery worker must execute the promotion (compose profile workers)",
    ).toBe("executed");
    expect(targetGradeId, "execute must set target_grade_id").toBeTruthy();

    // Target grade (next session) may not appear on the active-session list —
    // fetch by id and assert the promotion lineage FK.
    const target = await apiJson(adminApi, "GET", `/grades/${targetGradeId}`);
    expect(target.status, JSON.stringify(target.body)).toBe(200);
    expect((target.body.data as { promoted_from_grade_id: string | null }).promoted_from_grade_id).toBe(
      gradeId,
    );
  });
});
