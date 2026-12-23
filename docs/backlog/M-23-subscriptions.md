# M-23 — Subscriptions schema-only + Platform Admin CRUD

<!-- MODERNIZED: hardened-template gates apply (post-M-01a). Do not remove. -->
> **Hardened-template note (post-M-01a).** The foundation gates apply to **every ticket here regardless of its wording**, enforced via `.claude/CLAUDE.md` + CI:
> - **Data-model blocks are design intent, not literal DDL** — implement model-first (`alembic revision --autogenerate` → review; one concern per migration; ARCH §4.12).
> - **Every endpoint declares `response_model=`**; its FE type is generated via openapi-typescript (`schema.d.ts`), never hand-mirrored (AMENDMENTS A-002).
> - **Any ticket with a frontend** requires Vitest + RTL **and** a Playwright E2E of the acceptance path, plus the UX-acceptance checklist (reachable from nav, real content, scrollable, responsive, RTL, i18n).
> The per-ticket fields (API contract / Tests / UX acceptance) are added just-in-time when each ticket is implemented; their absence here does **not** waive the gates.

**Status:** drafted
**Estimated duration:** ~2-3 days (gap-only; tier schema + Platform Admin CRUD already shipped in M-01)
**Tickets:** T-260 through T-267
**Spec source:** `flow-13-subscriptions.md` v1 §3.1–§3.3 / §4 / §5.1–§5.3 / §6 launch limits / §7 launch notifications / §11 launch acceptance; `flow-1-platform-setup.md` §3.9; `flow-2-admin-coordinator-setup.md` Q7 (Coordinator read-only)

## Goal

Lock the Flow 13 **launch** subscription surface: schema complete enough that Phase 2 billing does not need a scramble of new tables, Platform Admin can create / edit / deprecate tiers, District and School Admins see a "Coming soon" Upgrade path, and **no** Stripe, payment, or cap enforcement ships.

**This milestone drafts ONLY what is missing.** M-01 T-022 already created the three tables and `/admin/subscription-tiers`. Do not rebuild that CRUD from scratch.

## Already built (do not re-ticket)

| Area | Evidence |
|---|---|
| `subscription_tiers`, `subscriptions`, `subscription_payments` tables | `api/alembic/versions/school/0007_subscription_tiers.py`, `0013_subscription_enum_types.py`; models in `api/app/features/subscriptions/models.py` |
| Platform Admin tier CRUD API | `api/app/features/subscriptions/router.py` (`GET/POST/PUT/DELETE /api/v1/admin/subscription-tiers`); `require_role("platform_admin")` |
| Platform Admin tier UI + nav | `frontend/src/app/admin/subscription-tiers/`; `frontend/src/app/admin/AdminShell.tsx` |
| Typed client + create contract test | `frontend/src/lib/api/index.ts` `subscriptionsApi`; `api/tests/test_admin_create_real_backend.py` |
| Self-study subscription gate is a no-op | `api/app/features/self_study/subscription_gate.py` (`enforced=False` when limits unset) |
| Stripe SDK not installed | `api/pyproject.toml` has no `stripe`; models only store nullable Stripe ID columns |

## Pre-draft audit (this session)

1. **Sources on disk:** Flow 13 v1, Flow 1 §3.9, Flow 2 Q7, ARCH §3.17 / §4.12 / §6.7 / §6.19 / §9.21 / §11.20 / §14.10 — present.
2. **BLOCKED-HOOK harvest:** no literal `BLOCKED-HOOK` targets M-23. Forward hooks folded: M-01 T-022 out-of-scope "District/School subscribe flow — placeholder in later milestones"; M-17 notes that subscription caps are a no-op until Flow 13. Cap **enforcement** stays out of launch (Flow 13 §9) and is re-deferred below.
3. **Stale-ref:** ARCH §3.17 still says "webhook flow per §11.18"; Stripe placeholder lives at **§11.20**. Tickets cite §11.20. Flow 13 sketch columns (`status` draft/published/deprecated, `currency`, period/grace fields) do not match the M-01 model (`is_active`, `applies_to`, `subscriber_id`) — T-260 closes that gap as intent, not by copying the sketch as DDL.
4. **Deps:** M-01 (schema + Platform Admin CRUD) and M-02 (District / School admin shells) are `done`.
5. **STACK_LOCK:** no `resolve-before M-23` items.
6. **Built-or-not:** District/School subscription pages, Coming-soon modal, scoped tier list, deprecate-not-delete, audit actions, launch notifications, and Stripe env placeholders are **missing**. Cap enforcement / Stripe billing remain out of scope.

## Scope boundary

- **In:** schema alignment (T-260), deprecate + launch validation + audit (T-261), launch notifications (T-262), scoped read APIs (T-263), District placeholder UI (T-264), School placeholder UI + Q1 hide (T-265), Stripe env placeholders + independent-tenant absence + self-study gate stays no-op (T-266), E2E + PR (T-267).
- **Out (Flow 13 §9 / TODO.md):** Stripe, payments, cap enforcement, feature flags by tier, recurring billing, invoices, refunds, webhooks, customer portal, tax, multi-currency, per-seat, downgrades, independent paid tiers, trials, coupons.
- **Self-study:** keep `check_self_study_subscription_limits` as a no-op at launch. Do **not** turn enforcement on in M-23.

**Demo at milestone end:**
- Platform Admin creates / edits / deprecates a tier; audit log records the actions; in-app notification fires
- District Admin opens Subscription → Upgrade → "Coming soon"; `subscriptions` table stays empty
- School Admin sees Upgrade only when the District has no subscription row; independent users see no subscription surfaces
- Grep finds no Stripe SDK; `STRIPE_API_KEY` / `STRIPE_WEBHOOK_SECRET` exist as empty placeholders

---

## T-260 — Align subscription schema to Flow 13 launch sketch

**Layer:** 6
**Milestone:** M-23
**Estimate:** 0.5 day
**Status:** done
**Commit:** `feb6939`

### Spec source
- `flow-13-subscriptions.md` §10 data-model sketch + §3.1 locked rules (Q2–Q5) + §6 launch limits

### ARCH source
- `ARCHITECTURE.md` §3.17 (schema-only at launch)
- `ARCHITECTURE.md` §4.2–§4.8, §4.12 (model-first)

### Depends on
- T-022 (M-01 tables already exist)

### What this ticket builds

**Backend only:** close the M-01 vs Flow 13 sketch gaps without dropping live M-01 columns that the admin UI still reads. Intent (not DDL): tier lifecycle `draft` / `published` / `deprecated` (map or replace `is_active`); `currency` default `PKR`; `created_by_user_id`; `deprecated_at`; subscription period / `grace_until` / `cancelled_at`; status includes `pending_payment` and `hard_suspended`; payments gain `currency` + `failure_reason`. Keep `subscriptions` and `subscription_payments` empty. One concern per autogenerated migration.

### API contract
- No new HTTP in this ticket.

### Tests
- **Backend:** model round-trip for the new fields; assert `subscriptions` row count stays 0 after migrate.

### Acceptance (demo script)

1. [ ] `alembic upgrade heads` applies cleanly on a DB that already has `school_0007` / `school_0013`
2. [ ] Existing Platform Admin tier create still round-trips
3. [ ] `subscriptions` and `subscription_payments` remain empty
4. [ ] Currency on new tiers is PKR

### Out of scope
- HTTP / UI (later tickets)
- Stripe webhook tables (`processed_webhook_events`) — Phase 2 per ARCH §11.20

### Notes / known gotchas
- Sketch is **intent**. Keep project mixins. Do not rename `applies_to` → `applies_to_role` unless the FE contract is updated in the same ticket; prefer additive columns + a documented alias in the Read schema.
- `subscriptions` table has **no rows at launch** (Flow 13 §3.2).

---

## T-261 — Platform Admin deprecate + launch validation + audit

**Layer:** 6
**Milestone:** M-23
**Estimate:** 0.5 day
**Status:** done
**Commit:** `ed48aa7`

### Spec source
- `flow-13-subscriptions.md` §3.1, §5.1, §6 launch limits, §11 ("create / edit / deprecate"; hard delete deferred)

### ARCH source
- `ARCHITECTURE.md` §3.17, §6.7, §6.19, §14.10

### Depends on
- T-260

### What this ticket builds

**Backend + existing admin UI:** replace hard/soft **delete** as the Platform Admin action with **deprecate** (reversible). Enforce launch validation: name ≤ 100, caps JSON valid and ≤ 16 KB, `pricing_monthly_pkr` ≥ 0, max 10 tiers per `applies_to` scope, PKR only. Invalid caps → `VALIDATION_ERROR`. Write audit actions for tier create / edit / deprecation.

### API contract
- **Endpoint(s):** keep `GET/POST/PUT /api/v1/admin/subscription-tiers`; add deprecate (or map DELETE to deprecate — do not physically remove rows)
- **Request / Response models:** existing `SubscriptionTierCreate` / `SubscriptionTierUpdate` / `SubscriptionTierRead` with `response_model=`
- **FE type:** generated `schema.d.ts`

### Tests
- **Backend:** pytest happy path + invalid caps + 11th tier in the same scope rejected + non-admin 403
- **Frontend:** Vitest for deprecate confirmation; deprecate is not a silent delete

### Acceptance (demo script)

1. [ ] Platform Admin creates a tier, edits it, deprecates it
2. [ ] Deprecated tier is no longer offered as a published option; row still exists
3. [ ] Invalid caps JSON is rejected
4. [ ] Audit log shows create / edit / deprecate

### Out of scope
- District/School pages (T-264 / T-265)
- Cap **enforcement** against live usage (Phase 2)

### UX acceptance
- [ ] `/admin/subscription-tiers` stays nav-reachable, four UI states, i18n, RTL-safe

---

## T-262 — Launch notifications for tier create / deprecate

**Layer:** 6
**Milestone:** M-23
**Estimate:** 0.5 day
**Status:** done
**Commit:** `b510908`

### Spec source
- `flow-13-subscriptions.md` §7 launch table
- `flow-1-platform-setup.md` notification row `system.subscription_tier_created`

### ARCH source
- `ARCHITECTURE.md` §9.21 (`system` namespace)

### Depends on
- T-261

### What this ticket builds

**Backend:** emit in-app `system.subscription_tier_created` and `system.subscription_tier_deprecated` to Platform Admins when those actions succeed. No email/SMS at launch.

### API contract
- No new public endpoints; notifications reuse the existing notifications API.

### Tests
- **Backend:** create and deprecate each enqueue/write the matching template key; a failed validation does not notify

### Acceptance (demo script)

1. [ ] Creating a tier produces an in-app notification for Platform Admin
2. [ ] Deprecating a tier produces the deprecate notification
3. [ ] Phase 2 `account.subscription_*` templates are **not** sent

### Out of scope
- Phase 2 billing notifications (Flow 13 §7)

---

## T-263 — Scoped tier list + subscription-state read APIs

**Layer:** 6
**Milestone:** M-23
**Estimate:** 0.5 day
**Status:** done
**Commit:** `cafcaf6`

### Spec source
- `flow-13-subscriptions.md` §4 (District/School view own-scope tiers; view own subscription state)
- `flow-2-admin-coordinator-setup.md` Q7 (Coordinator read-only)

### ARCH source
- `ARCHITECTURE.md` §3.17, §6.7, §6.19

### Depends on
- T-260

### What this ticket builds

**Backend:** District Admin and School Admin can list **published** tiers for their scope (`district` vs `school`). They can read own subscription state, which is `NO_SUBSCRIPTION` at launch because the table is empty. Coordinator may read own school's state. Writes stay Platform Admin only. Independent-tenant callers get 404 / no surface.

### API contract
- **Endpoint(s):** e.g. `GET /api/v1/subscription-tiers` (scope-filtered) and `GET /api/v1/subscriptions/me`
- **Response models:** `SubscriptionTierRead` list + a small `SubscriptionStateRead` (`status: no_subscription`)
- **FE type:** generated

### Tests
- **Backend:** District Admin sees only district-scoped published tiers; School Admin sees school-scoped; teacher 403; state read returns no_subscription; `subscriptions` still empty

### Acceptance (demo script)

1. [ ] District Admin lists published district tiers
2. [ ] School Admin lists published school tiers
3. [ ] Own-state read is `no_subscription`
4. [ ] Platform Admin CRUD remains forbidden to District/School Admin

### Out of scope
- Creating subscription rows
- UI (T-264 / T-265)

---

## T-264 — District Admin subscription page + Coming soon modal

**Layer:** 6
**Milestone:** M-23
**Estimate:** 0.5 day
**Status:** done
**Commit:** `e4bb8d2`

### Spec source
- `flow-13-subscriptions.md` §3.2, §5.2, §11

### ARCH source
- `ARCHITECTURE.md` §3.17
- `ARCHITECTURE.md` §12.8 (four UI states), §13 (i18n)

### Depends on
- T-263

### What this ticket builds

**Frontend + read API consumption:** `/admin/district/subscription` (or equivalent under the District Admin shell), reachable from `DistrictAdminShell` nav. Shows scoped published tiers, current state "no subscription", and an **Upgrade** button that opens a "Coming soon" modal. Modal confirm copy: subscriptions coming soon; all features available. No POST that inserts a `subscriptions` row.

### API contract
- Uses T-263 reads only. No subscribe write endpoint at launch.

### Tests
- **Frontend:** Vitest four states + modal open; Playwright `@smoke` District Admin opens the page from nav and sees the modal

### Acceptance (demo script)

1. [ ] District Admin nav reaches Subscription
2. [ ] Upgrade opens Coming soon; dismissing it changes no DB rows
3. [ ] Page handles loading / empty / error / success

### Out of scope
- Stripe Checkout
- School Admin page (T-265)

### UX acceptance
- [ ] Nav-reachable, real content, scroll, responsive, RTL, i18n keys (en/ur/sd/ps)

---

## T-265 — School Admin subscription page + District inheritance hide

**Layer:** 6
**Milestone:** M-23
**Estimate:** 0.5 day
**Status:** done
**Commit:** `2c864ad`

### Spec source
- `flow-13-subscriptions.md` §3.3, §5.2, Q1 inheritance, §11

### ARCH source
- `ARCHITECTURE.md` §3.17, §6.19
- `ARCHITECTURE.md` §12.8, §13

### Depends on
- T-263, T-264

### What this ticket builds

**Frontend + API guard:** School Admin Subscription page in `SchoolAdminShell`. Upgrade opens the same Coming soon modal **unless** the school's District has a subscription row — then the button is **HIDDEN**. Direct URL / API while hidden → `PRECONDITION_FAILED` "Your district already has a subscription." At launch the table is empty, so the button is visible; tests must still cover the hidden/precondition path with a fixture row.

### API contract
- Reuse T-263 reads. Optional `GET` that returns whether Upgrade is allowed for this school.
- Direct subscribe attempt while inherited → `PRECONDITION_FAILED`

### Tests
- **Backend:** fixture district subscription hides/blocks school Upgrade
- **Frontend:** Vitest visible vs hidden; Playwright `@smoke` School Admin sees Coming soon when district has no subscription

### Acceptance (demo script)

1. [ ] School Admin in a district with no subscription sees Upgrade → Coming soon
2. [ ] Fixture: district subscription exists → School Admin button hidden
3. [ ] Direct access in the hidden case returns `PRECONDITION_FAILED`
4. [ ] `subscriptions` is not written by the modal path

### Out of scope
- Coordinator dashboard widget (read API from T-263 is enough at launch)

### UX acceptance
- [ ] Nav-reachable, four states, i18n, RTL, responsive

---

## T-266 — Stripe placeholders, independent absence, self-study gate stays no-op

**Layer:** 6
**Milestone:** M-23
**Estimate:** 0.5 day
**Status:** done
**Commit:** `967bdaa`

### Spec source
- `flow-13-subscriptions.md` §5.3, §9, §11 ("NO Stripe"; env placeholders)
- `flow-8-self-study.md` §3.1 subscription no-op (M-17)

### ARCH source
- `ARCHITECTURE.md` §3.16, §3.17, §11.20
- `docs/ENV_VARS.md` (`STRIPE_API_KEY`, `STRIPE_WEBHOOK_SECRET`)

### Depends on
- T-260

### What this ticket builds

**Config + guards:** add empty `STRIPE_API_KEY` and `STRIPE_WEBHOOK_SECRET` to `.env.example` (already documented in ENV_VARS). Confirm no Stripe SDK and no `/webhooks/stripe`. Independent teacher/student shells show **no** subscription nav or pages. Self-study gate remains no-op (`enforced=False`); update the stale comment that said "enforcement lands in M-23" — launch Flow 13 forbids enforcement.

### API contract
- No new endpoints. Independent routes must not expose subscription writes.

### Tests
- **Backend:** grep/import test that `stripe` is not a dependency; self-study entry still reports `subscription_gate.enforced is False`
- **Frontend:** independent shells have no subscription nav item

### Acceptance (demo script)

1. [ ] `.env.example` lists both Stripe placeholders, empty
2. [ ] `grep -R stripe api/` finds only nullable ID columns / comments, no SDK import
3. [ ] Independent student/teacher UI has no Subscription page
4. [ ] Self-study still allows plans with the gate unset

### Out of scope
- Implementing cap enforcement
- Mounting the Phase 2 webhook

### Notes / known gotchas
- `BLOCKED-HOOK: subscription cap enforcement (including self-study max plans/uploads) → deferred-work series / Flow 13 §9 Phase 2 (M-23 keeps the no-op gate)`

---

## T-267 — E2E smoke + milestone PR

**Layer:** 6
**Milestone:** M-23
**Estimate:** 0.5 day
**Status:** done
**Commit:** `229caae`

### Spec source
- `flow-13-subscriptions.md` §11 launch acceptance

### ARCH source
- `ARCHITECTURE.md` §3.17, §11.20, §14.10

### Depends on
- T-260 through T-266

### What this ticket builds

**Test harness + close-out:** Playwright `@smoke`: Platform Admin deprecates a tier; District Admin opens Coming soon; School Admin sees Upgrade when district has no subscription. Open the milestone PR vs `staging` with "Sections read from ARCHITECTURE.md": §0, §3.17, §4.12, §6.7, §6.19, §9.21, §11.20, §14.10, §12.8, §13. Mark tickets done with SHAs.

### Tests
- Playwright `@smoke` covering the three roles above against the real composed backend where the create/update path exists

### Acceptance (demo script)

1. [ ] `@smoke` green in CI
2. [ ] PR lists ARCH sections read + Already-built vs new work
3. [ ] All T-260–T-266 `Status: done` with commit SHAs
4. [ ] `subscriptions` table still empty after the demo

### Out of scope
- M-18a drafting
- Phase 2 billing

---

## Soft dependencies / deferrals

- `BLOCKED-HOOK: subscription cap enforcement (including self-study max plans/uploads) → deferred-work series / Flow 13 §9 Phase 2 (M-23 keeps the no-op gate)`
- `BLOCKED-HOOK: Stripe checkout + webhooks + grace/hard-suspend billing lifecycle → deferred-work series / Flow 13 §3.4 + ARCH §11.20 (schema columns added in T-260; no payment code)`
- Flow 13 §8 open questions (independent paid tiers, per-seat, downgrades, refunds, enterprise invoicing) stay in TODO.md Phase 2.
