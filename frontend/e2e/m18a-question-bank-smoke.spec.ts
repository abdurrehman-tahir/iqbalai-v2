/**
 * T-277 — M-18a smoke: persist self-study question, diagnostic bank draw, queue due_at
 * (@smoke @mock).
 */
import { test, expect, type Page, type Route } from "@playwright/test";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

function envelope<T>(data: T) {
  return JSON.stringify({ data, message: "ok" });
}

async function installSelfStudyMocks(page: Page) {
  await page.route(`${API_BASE}/**`, async (route: Route) => {
    const url = new URL(route.request().url());
    let path = url.pathname.replace("/api/v1", "");
    if (path.length > 1 && path.endsWith("/")) path = path.slice(0, -1);
    const method = route.request().method();

    if (method === "GET" && path === "/auth/me") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({
          user_id: "ind-1",
          email: "indie@example.com",
          role: "independent_student",
          tenant_type: "independent",
          school_id: null,
          district_id: null,
        }),
      });
      return;
    }

    if (path.includes("/independent/students/me/onboarding")) {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({
          profile_complete: true,
          ready_to_study: true,
          exam_date_passed: false,
          profile: null,
        }),
      });
      return;
    }

    if (path === "/self-study/me/goal" && method === "GET") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({ goal: null }),
      });
      return;
    }

    if (path === "/self-study/me/materials" && method === "GET") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({ items: [] }),
      });
      return;
    }

    if (path === "/self-study/me/due-flashcards" && method === "GET") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({
          items: [
            {
              id: "fc-1",
              front_text: "What is inertia?",
              back_text: "Resistance to change",
              concept_tag: "inertia",
              due_at: "2026-12-30T12:00:00Z",
            },
          ],
          schedule_computed: false,
          schedule_owner: "flow_9",
        }),
      });
      return;
    }

    if (path === "/self-study/me/sessions" && method === "POST") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({
          id: "sess-1",
          tenant_type: "independent",
          mode: "self_study",
          status: "active",
          material_id: null,
          study_plan_id: null,
          retrieval_primary: "student_upload_chunks",
          retrieval_overlays: ["ai_knowledge"],
          reaches_flow7: false,
        }),
      });
      return;
    }

    if (
      path.startsWith("/self-study/me/sessions/") &&
      path.endsWith("/questions") &&
      method === "POST"
    ) {
      const body = route.request().postDataJSON() as { question_text?: string };
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({
          id: "q-1",
          tenant_type: "independent",
          student_user_id: "ind-1",
          session_id: "sess-1",
          material_id: null,
          topic_id: null,
          question_text: body.question_text ?? "",
          mode: "reference_self_study",
          content_element_ref: "session:sess-1",
          asked_at: "2026-12-30T00:00:00Z",
        }),
      });
      return;
    }

    if (path === "/self-study/me/prep-book-gate") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({ has_prep_book: false, allowed: false, error_message: null }),
      });
      return;
    }

    if (path === "/self-study/me/study-plan") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({ plan: null }),
      });
      return;
    }

    if (path === "/self-study/me/google-calendar") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({ enabled: false }),
      });
      return;
    }

    if (path === "/self-study/me/reminder-preferences") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({
          push_enabled: true,
          email_enabled: true,
          sms_enabled: true,
          timezone: "Asia/Karachi",
        }),
      });
      return;
    }

    if (path === "/self-study/me/entry") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({
          tenant_type: "independent",
          locked_to_self_study: true,
          active_mode: "self_study",
          state: {},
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

    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: envelope({}),
    });
  });
}

async function installDiagnosticMocks(page: Page) {
  await page.route(`${API_BASE}/**`, async (route: Route) => {
    const url = new URL(route.request().url());
    let path = url.pathname.replace("/api/v1", "");
    if (path.length > 1 && path.endsWith("/")) path = path.slice(0, -1);
    const method = route.request().method();

    if (method === "GET" && path === "/auth/me") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({
          user_id: "u-1",
          email: "student@example.com",
          role: "student",
          tenant_type: "school",
          school_id: "school-1",
          district_id: null,
        }),
      });
      return;
    }

    if (path === "/students/me/onboarding") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({ ready_to_study: true, show_complete_profile_banner: false }),
      });
      return;
    }

    if (method === "POST" && path === "/students/me/diagnostics/start") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: envelope({
          id: "d-bank",
          tenant_type: "school",
          student_user_id: "u-1",
          subject_id: "demo-subject",
          status: "in_progress",
          questions: [
            {
              id: "qb-00",
              prompt: "Banked question 0?",
              choices: ["Yes", "No"],
              topic: "s1",
            },
          ],
          answers: {},
          expires_at: new Date(Date.now() + 86_400_000).toISOString(),
        }),
      });
      return;
    }

    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: envelope({}),
    });
  });
}

test.describe("M-18a question bank collection @smoke @mock", () => {
  test("self-study question persists and due card shows queue due_at", async ({ page }) => {
    await installSelfStudyMocks(page);
    await page.goto("/independent/student/self-study");
    await expect(page.getByTestId("due-flashcard-due-at")).toBeVisible();
    await page.getByTestId("self-study-start-session").click();
    const ask = page.getByTestId("self-study-hybrid-widget");
    await ask.getByTestId("hybrid-text-input").fill("What is inertia?");
    await ask.getByTestId("hybrid-send-button").click();
    await expect(page.getByTestId("self-study-last-submit")).toContainText("What is inertia?");
  });

  test("diagnostic start renders banked items", async ({ page }) => {
    await installDiagnosticMocks(page);
    await page.goto("/student/diagnostics");
    await expect(page.getByText("Banked question 0?")).toBeVisible();
  });
});
