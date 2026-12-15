# M-22 — Promotion Workflow + Graduation Lifecycle

<!-- MODERNIZED: hardened-template gates apply (post-M-01a). Do not remove. -->
> **Hardened-template note (post-M-01a).** The foundation gates apply to **every ticket here regardless of its wording**, enforced via `.claude/CLAUDE.md` + CI:
> - **Data-model blocks are design intent, not literal DDL** — implement model-first (`alembic revision --autogenerate` → review; one concern per migration; ARCH §4.12).
> - **Every endpoint declares `response_model=`**; its FE type is generated via openapi-typescript (`schema.d.ts`), never hand-mirrored (AMENDMENTS A-002).
> - **Any ticket with a frontend** requires Vitest + RTL **and** a Playwright E2E of the acceptance path, plus the UX-acceptance checklist (reachable from nav, real content, scrollable, responsive, RTL, i18n).
> The per-ticket fields (API contract / Tests / UX acceptance) are added just-in-time when each ticket is implemented; their absence here does **not** waive the gates.


**Status:** drafted
**Estimated duration:** ~2-3 days (gap-only; graduation backend already shipped)
**Tickets:** T-250 through T-259
**Spec source:** `flow-2-admin-coordinator-setup.md` v3 §3.4 / §5.5 / acceptance "Promotion workflow"; `flow-4-student-onboarding.md` v3 §3.9 (graduation cascade trigger + early migrate)

## Goal

Year-end **promotion**: Coordinator initiates a per-grade request with an exclusion (held-back) list; School Admin (or higher per §6.19) approves; an atomic Celery task moves eligible students into the next-session Grade (creating it if needed), resets held-back students onto the new session in the same Grade, and — for the final grade — cascades into the **already-shipped** graduation / school-read-only / auto-migration path from M-06.

**This milestone drafts ONLY what is missing.** Graduation + migration shipped in M-06; grades already carry `promoted_from_grade_id`. Do not rebuild those surfaces.

## Already built (do not re-ticket)

| Area | Evidence |
|---|---|
| Graduation request + approve APIs | `api/app/features/graduation/` (`coordinator_router.py`, `school_admin_router.py`, `student_router.py`, `service.py`, `models.py`, `tasks.py`) |
| 6-month school-read-only + student banner | `GraduationService` + `frontend/src/app/student/StudentHomeClient.tsx` |
| Auto-migration Celery + reminders | `graduation.migrate_eligible_students`, `graduation.migration_reminder_sweep` in `api/app/tasks/beat_schedule.py`; `GRADUATION_GRACE_DAYS` / `GRADUATION_MIGRATION_MAX_ATTEMPTS` in `api/app/config.py` |
| Alumni / migration log + audit actions | `GraduationMigrationLog`; `graduation.*` in `api/app/features/audit/actions.py` |
| Promotion FK field on grades | `grades.promoted_from_grade_id` + index (`api/app/features/grades/models.py`, alembic `0023_grades` / `0028_grades_promoted_from_index`) |
| Enrollment `graduated` status | `StudentEnrollmentStatus.GRADUATED` in `api/app/features/student_enrollments/models.py` |

## Pre-draft audit (this session)

1. **Sources on disk:** Flow 2 v3 §3.4, Flow 4 v3 §3.9, ARCH §6.21 / §10.3–10.5 — present.
2. **BLOCKED-HOOK harvest:** no `BLOCKED-HOOK` targets M-22. Forward refs: M-03 notes "promotion to M-22"; CHANGE_LOG records promotion deferred from M-03.
3. **Stale-ref:** ARCH §6.21 endpoints match Flow 2 §3.4 state machine; cite those.
4. **Deps:** M-03 (grades/sessions/enrollments) and M-06 (graduation) are `done`.
5. **STACK_LOCK:** no `resolve-before` items for M-22.
6. **Built-or-not:** promotion feature package + promotion notifications/NATS + Coordinator/School Admin graduation **UI** + student early-migrate control are **missing**; graduation backend is present.

## Scope boundary

- **In:** promotion state machine (§6.21), exclusion list, atomic execute, final-grade → existing `GraduationService`, expire/reminder beats, promotion notifications/audit/NATS, missing graduation admin FE, student early-migrate button.
- **Out (spec / TODO):** bulk-promote-all Grades; promotion approval delegation; promotion preview before submit (`phase-2-promotion-preview`, `phase-2-promotion-delegation`); voluntary school→independent migrate *before* graduation (`phase-2-voluntary-migration`).
- **Coexistence:** M-06 per-student graduation APIs stay as an escape hatch for non-cohort cases. Final-grade **cohort** graduation is owned by promotion execute (T-254). Do not delete the M-06 APIs.

**Demo at milestone end:**
- Coordinator opens a Grade → "Promote" → checks held-back students → submits → School Admin notified
- School Admin approves → Celery executes → promoted students land in next-session Grade with `promoted_from_grade_id` set; held-back stay with new session
- Final-grade promotion → non-excluded students enter SCHOOL_READ_ONLY via existing graduation path; student can optionally "Migrate now"
- Unattended request expires at 60 days; 30-day reminder fires

---

## T-250 — Promotion data model (`grade_promotion_requests`)

**Layer:** 6
**Milestone:** M-22
**Estimate:** 0.5 day
**Status:** done
**Commit:** `47cb285`

### Spec source
- `flow-2-admin-coordinator-setup.md` §3.4 (state machine) + §10 data-model sketch (`grade_promotion_requests`)

### ARCH source
- `ARCHITECTURE.md` §6.21 (promotion approval workflow)
- `ARCHITECTURE.md` §4.2–§4.8, §4.12 (model-first migration)

### Depends on
- T-043 / T-077 (grades + enrollments — shipped in M-03 / M-06)

### What this ticket builds

**Backend only:** SQLAlchemy model + autogenerated school-schema migration for `grade_promotion_requests` (intent: school_id, initiating_grade_id, target_grade_id nullable until execute, initiated_by, exclusion_list JSONB, status enum per §6.21, requested/approved/executed timestamps, rejection_reason, failure_reason, retry_count). Repository + Pydantic read/create schemas. No HTTP yet.

### Acceptance (demo script)

1. [ ] Model lands via `--autogenerate`; migration reviewed (one concern)
2. [ ] Unit test: create a pending request row with an exclusion list round-trips
3. [ ] Status enum matches §6.21 (`pending_approval` / `approved` / `rejected` / `executing` / `executed` / `expired` / `failed`)

### Out of scope
- HTTP routes (T-251/T-252)
- Celery execute (T-253)

### Notes / known gotchas
- Data-model in the Flow 2 sketch is **intent**, not DDL. Use project mixins (Audit/SoftDelete/Tenant) as appropriate; do not hand-copy the sketch columns blindly.

---

## T-251 — Coordinator initiates promotion (API + exclusion-list UI)

**Layer:** 6
**Milestone:** M-22
**Estimate:** 1 day
**Status:** done
**Commit:** `34667b4`

### Spec source
- `flow-2-admin-coordinator-setup.md` §3.4 (per-grade initiation, exclusion checkboxes) + permissions matrix

### ARCH source
- `ARCHITECTURE.md` §6.21 (`POST /api/v1/grades/:grade_id/promotion-requests`)
- `ARCHITECTURE.md` §6.7 / §6.19 (role + scope + inheritance)

### Depends on
- T-250

### What this ticket builds

**Backend:** `POST` initiate + `GET` request by id for scoped Coordinator. Body: optional target Grade name/session preview fields + `exclusion_list` of student_user_ids. Enforce `require_role('coordinator')` + `require_scope` on the initiating Grade. Max one `pending_approval` per Grade (spec limit: 12 pending per school). Emit `promotion.requested` (stub OK if NATS wired in T-257).

**Frontend:** On Coordinator Grade detail / roster, "Promote to next session" flow: full roster with held-back checkboxes, confirm, submit. Loading / empty / error / success states; nav-reachable; i18n keys.

### Acceptance (demo script)

1. [ ] Coordinator opens Grade 10 roster → Promote → checks two held-back students → submits
2. [ ] Request appears as `pending_approval` with those two in exclusion_list
3. [ ] Second pending request for same Grade → rejected (`CONFLICT` / precondition)
4. [ ] Coordinator outside grade scope → 404/403 per §3.13 / §6.7
5. [ ] Vitest+RTL four states + Playwright `@smoke` on the initiate path

### Out of scope
- Approval UI (T-252)
- Execute (T-253)
- Promotion preview before submit (phase-2)

### Notes / known gotchas
- IqbalAI does **not** compute pass/fail — exclusion list is manual (coaching-not-grading).

---

## T-252 — School Admin approval queue (approve / reject)

**Layer:** 6
**Milestone:** M-22
**Estimate:** 1 day
**Status:** done
**Commit:** `804d1dc`

### Spec source
- `flow-2-admin-coordinator-setup.md` §3.4 (approval gate) + §7 notifications (pending)

### ARCH source
- `ARCHITECTURE.md` §6.21 (list / approve / reject endpoints + §6.19 inheritance)

### Depends on
- T-251

### What this ticket builds

**Backend:** `GET /api/v1/promotion-requests?status=pending_approval`, `POST .../approve`, `POST .../reject` with reason. Auth: School Admin (District/Platform inherit). On approve → status `approved` and enqueue execute task (T-253 implements the task body; wire the delay call here once task exists, or no-op stub with TODO cleared in T-253).

**Frontend:** School Admin "Promotion approvals" page: queue of pending requests (grade, session, exclusion count, initiator), Approve / Reject with reason. Four UI states + i18n + nav entry.

### Acceptance (demo script)

1. [ ] School Admin sees the pending request from T-251 and is notified (notif full wiring may land in T-257 — at minimum in-app list)
2. [ ] Approve → status `approved` (then `executing` once T-253 hooked)
3. [ ] Reject with reason → `rejected`; Coordinator can re-initiate
4. [ ] District Admin can approve a school in their district (§6.19)
5. [ ] Vitest+RTL + Playwright `@smoke`

### Out of scope
- Atomic student moves (T-253)
- Approval delegation to a deputy (phase-2)

---

## T-253 — Atomic Celery execute (non-final grades)

**Layer:** 6
**Milestone:** M-22
**Estimate:** 1 day
**Status:** done
**Commit:** `45d82a2`

### Spec source
- `flow-2-admin-coordinator-setup.md` §3.4 (atomic transaction, held-back rules) + §5.5 edge cases

### ARCH source
- `ARCHITECTURE.md` §6.21 (execute_promotion sketch) + §10.3–§10.5 (`@tenant_task`, retries)

### Depends on
- T-252

### What this ticket builds

**Backend:** `promotions/tasks.py` `@tenant_task(max_retries=5)` that, in one DB transaction: ensure/create target Grade for next session; set `promoted_from_grade_id`; re-enroll eligible students into target Grade/Section (default section rules from M-03/M-06); for exclusion_list, keep students on initiating Grade but roll `academic_session` to the new session (previous-session data preserved). Status `executing` → `executed` or `failed` after retries; Platform Admin notified on terminal failure. Soft time limit 10 minutes per Flow 2 limits.

### Acceptance (demo script)

1. [ ] Approve a Grade 9→10 promotion with 1 held-back → eligible students appear in new Grade 10 session; held-back remains Grade 9 with new session
2. [ ] Target Grade `promoted_from_grade_id` points at initiating Grade
3. [ ] Forced mid-task failure rolls back; retry; after 5 failures status=`failed` and Platform Admin path fires (mocked in unit test)
4. [ ] DEACTIVATED students in roster are skipped (Flow 2 §5.5)

### Out of scope
- Final-grade → graduation cascade (T-254)
- Expire beat (T-255)

### Notes / known gotchas
- Disposable engine / `run_db()` for Celery — never the API session factory ([AUDIT_LOG async-engine-loop]).
- Autouse AsyncMock side-effect fixtures in the same commit ([test-side-effect-isolation]).

---

## T-254 — Final-grade promotion → graduation cascade

**Layer:** 6
**Milestone:** M-22
**Estimate:** 0.5 day
**Status:** done
**Commit:** `31cb40e`

### Spec source
- `flow-2-admin-coordinator-setup.md` §3.4 (Grade 12 → GRADUATED)
- `flow-4-student-onboarding.md` §3.9 (cohort via promotion request)

### ARCH source
- `ARCHITECTURE.md` §6.21 (final paragraph: Grade 12 triggers graduation cascade)

### Depends on
- T-253, T-085/T-086 (graduation service — shipped)

### What this ticket builds

**Backend:** When initiating Grade `level_ordinal >= FINAL_GRADE_LEVEL_ORDINAL`, execute path does **not** create a next Grade for eligible students. Instead call into existing `GraduationService` to mark each non-excluded student GRADUATED / SCHOOL_READ_ONLY and schedule migration (same as approve-graduation today). Excluded (held-back) students stay in final Grade for the new session (same held-back rule as T-253). Persist the promotion request as `executed` with a graduation cohort marker/count.

### Acceptance (demo script)

1. [ ] Promote final Grade with 1 held-back → eligible students show school-read-only banner; held-back remains active final-grade enrollment for new session
2. [ ] Migration log rows created for eligible students (reuse M-06 tables)
3. [ ] Existing per-student graduation APIs still work for a single mid-year case (regression)
4. [ ] Unit test: cascade calls GraduationService (mocked) once per eligible student; never for excluded

### Out of scope
- Rebuilding migration (already shipped)
- Early-migrate button (T-256)

### Notes / known gotchas
- Prefer composing `GraduationService` over duplicating enrollment status writes.

---

## T-255 — Expire unattended + 30-day reminder beat

**Layer:** 6
**Milestone:** M-22
**Estimate:** 0.5 day
**Status:** done
**Commit:** `a6dadec`

### Spec source
- `flow-2-admin-coordinator-setup.md` §3.4 / acceptance (60-day expire, 30-day reminder)

### ARCH source
- `ARCHITECTURE.md` §6.21 (`expired` state) + §10.6 beat schedule

### Depends on
- T-251

### What this ticket builds

**Backend:** Beat task `promotion.expire_unattended` (daily): mark `pending_approval` older than 60 days as `expired`; at 30 days send reminder notification to School Admin (full template wiring may complete in T-257). Coordinator notified on expire (`account.promotion_expired`).

### Acceptance (demo script)

1. [ ] Time-warped request at 30 days → reminder path invoked (unit test)
2. [ ] Time-warped request at 60 days → status `expired`; can re-initiate
3. [ ] Beat entry registered in `beat_schedule.py`

### Out of scope
- Full multi-language template polish if already covered by T-257 — wire the event key here at minimum

---

## T-256 — Graduation admin FE gap + student early-migrate

**Layer:** 6
**Milestone:** M-22
**Estimate:** 1 day
**Status:** done
**Commit:** `a3e8490`

### Spec source
- `flow-4-student-onboarding.md` §3.9 (student communication; early migrate recommendation / acceptance)
- M-06 T-085 (UI was backend-first; Coordinator/School Admin pages never shipped)

### ARCH source
- Existing graduation routes in OpenAPI (`/api/v1/graduation/requests`, `/api/v1/school/admin/graduation/requests/...`, `/api/v1/students/me/graduation`)

### Depends on
- T-085/T-086 (shipped APIs)

### What this ticket builds

**Frontend:** (1) Coordinator page to list/create per-student graduation requests (escape hatch alongside cohort promotion). (2) School Admin approval list for those requests (approve). (3) On student home when `school_read_only`, a "Migrate to Independent now" control with explicit confirm that calls a thin new student endpoint wrapping the existing atomic migrate task (or expose if already internal-only — add `POST /api/v1/students/me/graduation/migrate-now` if missing).

**Backend:** Only the early-migrate endpoint + auth/`PRECONDITION_FAILED` guards if not already exposed; reuse migration task.

### Acceptance (demo script)

1. [ ] Coordinator can request graduation for one final-grade student via UI; School Admin approves; banner appears
2. [ ] Graduated student confirms "Migrate now" → lands in independent tenant (test with mocks / time-warp harness)
3. [ ] Non-graduated student calling migrate-now → precondition failure
4. [ ] Vitest+RTL + Playwright `@smoke` for admin approve + student migrate-now

### Out of scope
- Voluntary migrate **before** graduation (`phase-2-voluntary-migration`)
- Rebuilding migration atomicity

### Notes / known gotchas
- Cohort path (T-254) is canonical for year-end; this ticket closes the M-06 FE hole and the spec's early-migrate acceptance line.

---

## T-257 — Promotion notifications + NATS + audit

**Layer:** 6
**Milestone:** M-22
**Estimate:** 0.5 day
**Status:** done
**Commit:** `3367c62`

### Spec source
- `flow-2-admin-coordinator-setup.md` §7 (account + lectures promotion/graduation notification keys)

### ARCH source
- `ARCHITECTURE.md` §9 (events `promotion.*`) + §14.10 audit + §9.21 namespaces

### Depends on
- T-251, T-252, T-253, T-254

### What this ticket builds

**Backend:** Emit and template: `account.promotion_pending_approval`, `account.promotion_approved`, `account.promotion_rejected`, `account.promotion_expired`, `account.promotion_execution_failed`, `lectures.promoted`, `lectures.held_back` (plus reuse existing graduation notifs on cascade). NATS: `promotion.requested|approved|executed|failed`. Audit actions for request/approve/reject/execute/fail. Register labels on the existing audit FE map.

### Acceptance (demo script)

1. [ ] Approve path produces audit row + NATS event (asserted in unit/API tests with mocks)
2. [ ] Held-back student receives `lectures.held_back`; promoted receives `lectures.promoted`
3. [ ] Failure-after-retries notifies Platform Admin key

### Out of scope
- New notification transport channels

---

## T-258 — Permissions matrix, i18n, school-tenant only

**Layer:** 6
**Milestone:** M-22
**Estimate:** 0.5 day
**Status:** done
**Commit:** `acf197a`

### Spec source
- `flow-2-admin-coordinator-setup.md` §4 (permissions) + §13 i18n expectations via project norms

### ARCH source
- `ARCHITECTURE.md` §6.19, §3.13 (cross-tenant 404), §13 (i18n)

### Depends on
- T-251–T-257

### What this ticket builds

**Backend + frontend:** Sweep: every new string through `next-intl` (en/ur/sd/ps keys); confirm independent-tenant routes 404 for promotion/graduation-admin; inheritance tests for District/Platform on approve; Coordinator cannot approve.

### Acceptance (demo script)

1. [ ] Independent user hitting promotion endpoints → 404
2. [ ] Locale switch shows translated Promote / Approve strings (spot-check ur)
3. [ ] Exhaustive role tests derived from role union (frontend-master Rule 14) for who can initiate vs approve

### Out of scope
- New roles

---

## T-259 — E2E smoke + milestone PR

**Layer:** 6
**Milestone:** M-22
**Estimate:** 0.5 day
**Status:** done
**Commit:** `9d6458b`

### Spec source
- Flow 2 promotion acceptance block + Flow 4 §3.9 cascade

### ARCH source
- `ARCHITECTURE.md` §6.21

### Depends on
- T-250 through T-258

### What this ticket builds

**Test harness + close-out:** Playwright journey: Coordinator initiates (exclusion) → School Admin approves → assert enrollments / `promoted_from_grade_id` → final-grade path asserts SCHOOL_READ_ONLY → (optional time-warp) migrate. Open the milestone PR vs `staging` with "Sections read from ARCHITECTURE.md": §0, §6.21, §10.3–10.5, §3.13, §6.19, §14.10. Mark tickets done with SHAs; ROADMAP roll-up via CI.

### Acceptance (demo script)

1. [ ] `@smoke` / `@journey` green in CI against composed backend
2. [ ] PR description lists ARCH sections read + Already-built vs new work
3. [ ] All T-250–T-258 `Status: done` with commit SHAs

### Out of scope
- M-23 subscriptions drafting

---

## Soft dependencies / deferrals

- `BLOCKED-HOOK: bulk-promote-all Grades → deferred-work series (phase-2 bulk promote)`
- `BLOCKED-HOOK: promotion approval delegation + preview → deferred-work series (phase-2-promotion-delegation / phase-2-promotion-preview)`
- `BLOCKED-HOOK: voluntary school→independent migrate before graduation → deferred-work series (phase-2-voluntary-migration)`
