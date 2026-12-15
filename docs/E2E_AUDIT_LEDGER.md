# Completed-milestone E2E audit ledger

**Date:** 2026-12-07  
**Branch:** `milestone/M-16-next-day-review`  
**Scope:** M-00 → M-16 (incl. M-01a, M-07a) live Playwright audit (plan 1B + 2B)

## Stack bring-up

- Compose: postgres, redis, authentik-*, api, minio, nats, qdrant, celery-worker
- Dual schemas + `alembic upgrade heads`
- Authentik OIDC blueprint + `seed_dev` + `seed_e2e_auth_users`
- Local port conflicts: temporarily stopped `muster-redis`, `ai-talent-agent-*` to free 6379/8000/3000
- Hosts alias for `authentik-server` blocked without admin; `OIDC_AUTHORIZE_URL` uses `localhost:9000` (OK)

## Baseline results

| Suite | Result |
|---|---|
| `@smoke` mock (`--grep-invert @real`) | **57 passed** (after teacher-reference fix) |
| `@real` (auth + admin-create) | **12 passed**, 5 skipped (`TEST_*_TOKEN` unset for admin-create-real) |
| `@journey @real` (new) | **16 passed** |

## Issues found → fixed

| Milestone / area | Root cause | Fix |
|---|---|---|
| Teacher reference `@smoke` | Controlled title input cleared / submit race; missing onboarding mock | Harden selectors + wait for hydration; mock `/teachers/me/onboarding` |
| Shared auth helpers | Duplicated login code blocked journey reuse | Extract `frontend/e2e/helpers/real-auth.ts` |
| Teacher journeys M-04/M-09/M-16 | Seed teacher hits onboarding gate | `completeTeacherOnboardingIfNeeded` in journey helper |
| Nested `<main>` (a11y) | `TeacherShell` + reviews/lecture clients each rendered `<main>` | Inner landmarks → `<div>` |
| Journey selectors | Strict-mode multi-match / missing routes | Use `.first()`, correct paths (`/teacher/lectures/new`, signup heading) |

## New journey coverage (`@journey @real`)

| Spec | Covers |
|---|---|
| `m01-platform-setup-journey.spec.ts` | M-01 + M-01a nav |
| `m02-school-onboarding-journey.spec.ts` | District create + school admin shell |
| `m03-curriculum-structure-journey.spec.ts` | Subjects create + grades |
| `m04-teacher-library-journey.spec.ts` | Library + reference upload UI |
| `m05-independent-journey.spec.ts` | Independent teacher + signup |
| `m06-student-parent-journey.spec.ts` | Student/parent shells + coordinator enroll UI |
| `m07-exam-framework-journey.spec.ts` | Exam frameworks admin |
| `m08-mode-diagnostic-journey.spec.ts` | Diagnostics route |
| `m09-m11-lecture-publish-journey.spec.ts` | Lecture wizard entry |
| `m12-m15-student-study-journey.spec.ts` | Student study surfaces |
| `m16-next-day-review-journey.spec.ts` | Daily reviews + M-00 health |
| `auth-real.spec.ts` (existing) | M-07a per-role login |

## Known gaps / follow-ups

- `admin-create-real` still needs `TEST_PLATFORM_ADMIN_TOKEN` / `TEST_COORDINATOR_TOKEN` (cookie after UI login) for create-contract coverage.
- Full LLM lecture generate → publish → student quiz chain needs provider keys + stable workers; journeys assert live UI entry, not model quality.
- Independent Platform Library has no dedicated FE route under `/independent/teacher/library` in this tree — M-05 proves shell + signup.
- Do not commit `.env` (local E2E credential resets).

## Re-run commands (Windows PowerShell)

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = "$env:LOCALAPPDATA\ms-playwright"
$env:REAL_BACKEND_URL = "http://localhost:8000/api/v1"
$env:NEXT_PUBLIC_AUTHENTIK_URL = "http://localhost:9000"
$env:NEXT_PUBLIC_APP_URL = "http://localhost:3000"
$env:NEXT_PUBLIC_AUTHENTIK_CLIENT_ID = "iqbalai-api"
$env:E2E_SEED_PASSWORD = "IqbalAI-E2E-Seed-Dev-Only-2026!"

# Mock smoke
$env:PLAYWRIGHT_BYPASS_AUTH_MIDDLEWARE = "1"
pnpm --dir frontend e2e -- --grep "@smoke" --grep-invert "@real"

# Live auth + journeys
Remove-Item Env:PLAYWRIGHT_BYPASS_AUTH_MIDDLEWARE
pnpm --dir frontend e2e -- --grep "@real"
```
