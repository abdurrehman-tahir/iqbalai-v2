# AMENDMENTS.md — Architecture decisions that changed after launch

**Status:** Locked process. Append-only log.
**Owner:** @abdurrehman-tahir
**Purpose:** When reality contradicts an `ARCHITECTURE.md` decision, this is where we document the change. Different from `DEVIATIONS.md`.

---

## When to use this file

| File | Use for |
|---|---|
| `DEVIATIONS.md` | "I'm using a library outside `STACK_LOCK.md` — here's why." Pre-approved exceptions to the locked stack. |
| `AMENDMENTS.md` (this file) | "We said X in `ARCHITECTURE.md` §N. We now say Y because reality showed us X was wrong/incomplete." Architecture-level changes. |
| `TODO.md` | "We deferred X to Phase 2+. Not done yet." Future work. |

If you're about to silently ignore something in ARCHITECTURE.md because "it doesn't quite work in practice," **stop**. That's an amendment. File one here.

---

## The process

1. **You hit something where the locked architecture doesn't fit reality.** Example: §10.6 says beat is a singleton, but you discovered a way to safely run it as a pair with `redbeat` locking, and you want to do that.
2. **Open a PR with two changes:**
   - Update `ARCHITECTURE.md` to the new decision (with the OLD text struck through or rewritten in place).
   - Add an entry to this file (see template below).
3. **Abd. reviews and approves.** This is the same gate as any other architecture change — not lower-bar.
4. **On merge,** the amendment is locked in. Future readers see both the new architecture AND the history of how it got there.

**Never** edit `ARCHITECTURE.md` without a matching `AMENDMENTS.md` entry. Silent drift is forbidden — that's the whole point of this file.

---

## Amendment template

Copy this block for every new amendment:

```markdown
## A-NNN — <short title>

- **Date:** YYYY-MM-DD
- **Author:** @<github-handle>
- **Affects:** `ARCHITECTURE.md` §<X.Y>
- **Status:** approved | reverted

### What changed

<One paragraph: what was the old decision, what's the new one.>

### Why

<What made us change our minds? A bug? A measurement? A failed deploy? A new product requirement? Be specific.>

### What we considered before deciding

<Other options we evaluated. Why we picked this one.>

### Migration

<If existing code or data needs to change to match, list the steps. If not, say "no migration needed."

### What this DOES NOT change

<Things people might assume changed but actually didn't. Helps prevent over-correction.>

### Related

- Original section: `ARCHITECTURE.md` §<X.Y>
- Related PRs: #NNN, #NNN
```

---

## Amendments

(Append below this line. Newest at the top.)

## A-008 — In-house credentials and Redis sessions (remove Authentik/OIDC)

- **Date:** 2026-12-29
- **Author:** @shahabkhalid253-dev
- **Affects:** `ARCHITECTURE.md` §3.12, §5.14, §6.1–§6.12, §6.16–§6.17, §6.22; **A-003** (WS uses shared session resolver, not `decode_jwt`)
- **Status:** drafted (implementation in progress on M-24)

### What changed

Identity moves from Authentik OIDC/JWT to our API: `public.auth_identities` (email/password, subject = existing `authentik_id`), opaque `iqbalai_access` sessions in Redis, Argon2id hashing, email verify/reset tokens in `public.auth_email_tokens`. Role and tenant scope come only from `school.users` / `independent.users`.

### Why

Branded `/login`, fewer moving parts, no external IDP in the request path; §6.2 already anticipated retaining `authentik_id` as an opaque subject.

### Migration

Idempotent `scripts/migrate_authentik_users.py` (Phase 4); Authentik compose/volumes kept until operator confirms cutover.

### What this DOES NOT change

Column name `authentik_id`; `claims["sub"]` usages; nine roles; dual Postgres schemas.

### Related

- M-24 T-278–T-293

---

## A-007 — Append plan/adherence `self_study.*` subjects (Flow 8 / M-17)

- **Date:** 2026-10-16
- **Author:** @shahabkhalid253-dev
- **Affects:** `ARCHITECTURE.md` §9.3
- **Status:** drafted (pending Abd. sign-off with M-17 PR)

### What changed

§9.3 gains `self_study.plan_generated`, `self_study.adherence_updated`, `self_study.adherence_alert`.

### Why

T-215 / T-219 emit plan + adherence signals for Flow 9; A-003 deferred these subjects to later M-17 tickets.

### Migration

Relies on A-005 `self_study.>` stream filter.

### Related

- A-005, A-006; M-17 T-215 / T-219

---

## A-006 — Append `self_study.material_uploaded` to NATS subject taxonomy (Flow 8 / M-17)

- **Date:** 2026-10-15
- **Author:** @shahabkhalid253-dev
- **Affects:** `ARCHITECTURE.md` §9.3
- **Status:** drafted (pending Abd. sign-off with M-17 PR)

### What changed

§9.3 locked subject list gains `self_study.material_uploaded` (Instant Answer and Add-to-Library both emit it).

### Why

Flow 8 §3.3 / M-17 T-212 requires a NATS interaction event even for ephemeral Instant Answer uploads (Cognitive DNA signal). Stream filter `self_study.>` was already added in A-005.

### What we considered before deciding

Reuse `student.upload.completed` under `student.>` — rejected; Flow 8 names materials under `self_study.*`.

### Migration

No data migration. Relies on A-005's `self_study.>` stream filter.

### Related

- A-005; Flow 8 §3.3; M-17 T-212

---

## A-005 — Append `self_study.goal_*` to NATS subject taxonomy (Flow 8 / M-17)

- **Date:** 2026-10-15
- **Author:** @shahabkhalid253-dev
- **Affects:** `ARCHITECTURE.md` §9.3, §9.4 (and §16.8 stream summary)
- **Status:** drafted (pending Abd. sign-off with M-17 PR)

### What changed

§9.3 locked subject list gains `self_study.goal_set` and `self_study.goal_achieved`. §9.4 `student-events` stream subject filter gains `self_study.>`.

### Why

Flow 8 §3.2 / M-17 T-211 requires publishing goal set / achievement events for Cognitive DNA (Flow 9) to consume later. The launch taxonomy had no `self_study.*` subjects. Subjects are append-only — adding the names and binding them to `student-events` (student learning firehose) is the locked process.

### What we considered before deciding

(1) Alias under `student.goal.set` to reuse the existing `student.>` wildcard — would avoid a stream-filter change but diverges from Flow 8's `self_study.*` naming (also the locked notification namespace). (2) Append `self_study.goal_set` / `self_study.goal_achieved` + `self_study.>` on `student-events`. Chose (2).

### Migration

No data migration. Ops must update the `student-events` stream subject filter to include `self_study.>` before the events are durably retained in JetStream.

### What this DOES NOT change

Cognitive DNA consumption (Flow 9 / M-18), reminder/adherence subjects (later M-17 tickets), or any other §9.3 subject.

### Related

- `ARCHITECTURE.md` §9.3, §9.4; Flow 8 §3.2 / §10; M-17 T-211

---

## A-004 — Append `mini_lecture.generated` to NATS subject taxonomy (Flow 7 / M-16)

- **Date:** 2026-10-15
- **Author:** @hamza5588
- **Affects:** `ARCHITECTURE.md` §9.3, §9.4
- **Status:** drafted (pending Abd. sign-off with M-16 PR)

### What changed

§9.3 locked subject list gains `mini_lecture.generated`. §9.4 `content-events` stream subject filter gains `mini_lecture.>`.

### Why

Flow 7 §3.4 / M-16 T-198 requires publishing `mini_lecture.generated` when a corrective mini-lecture is produced from a qualifying review cluster. The launch taxonomy (§9.3) listed lecture lifecycle subjects but not this Flow 7 event. Subjects are append-only — adding the name (and binding it to `content-events`) is the locked process.

### What we considered before deciding

(1) Alias as `lecture.mini_generated` under the existing `lecture.>` wildcard — would avoid a stream-filter change but diverges from the Flow 7 spec name teachers/ops will search for. (2) Append `mini_lecture.generated` + `mini_lecture.>` on `content-events` — matches the spec literally and keeps content lifecycle events together. Chose (2).

### Migration

No data migration. Ops must recreate/update the `content-events` stream subject filter to include `mini_lecture.>` (or add a mirror consumer) before the event is durably retained in JetStream. Publishers already emit the subject from T-198 code.

### What this DOES NOT change

Lecture generation Pattern S, scoring (T-199), distribution (T-204), or any other §9.3 subject. Web-search remains disabled for mini-lectures (Flow 7 §3.4) independently of this event name.

### Related

- `ARCHITECTURE.md` §9.3, §9.4; Flow 7 §3.4; M-16 T-198

---

## A-003 — WebSocket auth via HttpOnly cookie, not Sec-WebSocket-Protocol

- **Date:** 2026-07-31
- **Author:** @shahabkhalid253-dev
- **Affects:** `ARCHITECTURE.md` §5.12
- **Status:** approved (pending Abd. sign-off on the T-117 PR — same review gate as any other architecture change)

### What changed

§5.12 specified WS auth as "JWT in the `Sec-WebSocket-Protocol` header." We now authenticate WebSocket connections the same way as REST: the `iqbalai_access` HttpOnly cookie, read from `websocket.cookies` on the handshake request. `Sec-WebSocket-Protocol` is not used for auth.

### Why

§5.12 was written assuming bearer-token auth reachable from JS (hence "browsers can't set custom headers on WS upgrade... bearer-in-subprotocol"). T-244/T-245 moved all auth to an HttpOnly `iqbalai_access` cookie specifically so the token is **never JS-accessible** (§6.17). That closed off the only way a frontend could populate a `Sec-WebSocket-Protocol` value — there is no readable token left to put there. Implementing T-117 (lecture generation streaming, the first WebSocket feature in the codebase) surfaced this: the locked mechanism cannot be implemented against the current auth model without either reintroducing a JS-readable token (reopening the exact surface T-245 closed) or changing the WS auth mechanism.

### What we considered before deciding

(1) Mint a short-lived, single-use WS token via a new endpoint, handed to JS and passed as the subprotocol — keeps §5.12's literal shape but reintroduces a JS-readable credential and adds an endpoint + token-lifecycle surface for one use case. (2) Cookie-based WS auth — browsers attach same-origin cookies to the WS handshake automatically (it's an HTTP GET under the hood) with zero frontend changes, and it reuses the exact validation path (`decode_jwt`, blacklist check, active-user resolution) already used for REST. Chose (2): no new credential surface, no frontend changes, consistent with how every other authenticated request in this codebase already works.

### Migration

No data migration. Code impact: `infrastructure/realtime/` WS routes read `websocket.cookies.get(ACCESS_COOKIE)` instead of a subprotocol header, then run the same `decode_jwt` / blacklist / active-user resolution `AuthMiddleware.dispatch` uses for REST (refactored into a shared helper so the logic isn't duplicated). No existing REST auth code changes.

### What this DOES NOT change

REST auth (`AuthMiddleware`, cookie names, `_extract_access_token`) is unchanged — this only affects the WS handshake's auth mechanism. The WS message format, event-type taxonomy, heartbeat/timeout values, and Redis pub/sub fan-out in the rest of §5.12/§16.9/§9.12/§9.13 are unaffected.

### Related

- `ARCHITECTURE.md` §5.12, §16.9, §6.17; T-117 (M-09, first WebSocket feature)

---

## A-002 — TS API types generated from OpenAPI (brought forward from Phase 2)

- **Date:** 2026-05-29
- **Author:** @abdurrehman-tahir
- **Affects:** `ARCHITECTURE.md` §12.4, §2.13
- **Status:** approved

### What changed

§12.4 + §2.13 specified that `types.ts` TypeScript types are hand-mirrored from backend Pydantic models, with auto-generation deferred to Phase 2 (TODO). We now **generate** them from the backend OpenAPI via **openapi-typescript** (`frontend/src/lib/api/schema.d.ts`), **at launch (M-01a)**. Hand-mirroring is forbidden; `types.ts` re-exports the generated schema.

### Why

Manual type-mirroring is the structural root cause of the FE↔BE integration failures observed while implementing M-00/M-01 (backend correct, frontend calling mismatched request/response shapes). Drift is unavoidable while two type definitions are maintained by hand. openapi-typescript is build-time, zero-runtime, MIT, and pairs with the already-locked TanStack Query layer — pulling it forward is cheap and removes the entire drift class rather than papering over it.

### What we considered before deciding

`orval` (generates hooks + types — heavier; would duplicate the locked hand-written `api.ts`/TanStack hook layer); staying manual (rejected — it is the root cause); a runtime-only Zod validation layer (doesn't catch compile-time drift). Chose **openapi-typescript**: lightest, types-only, leaves the locked `api.ts` hook pattern intact.

### Migration

M-01a adds the generator + a CI drift check; existing M-00/M-01 `api.ts`/`types.ts` are regenerated against the live OpenAPI as part of the M-01a audit-fix tickets. `response_model=` is now mandatory on every endpoint (STACK_LOCK §1) so the generated OpenAPI is complete.

### What this DOES NOT change

The locked `api.ts` client-object pattern, the TanStack Query hooks, and the base `apiClient` (§12.4/§12.5) stay exactly as-is — only the *types* feeding them become generated. `schemas.ts` Zod schemas for form validation remain (now derived from generated types).

### Related

- `ARCHITECTURE.md` §12.4, §12.5, §2.13; `STACK_LOCK.md` §2 (openapi-typescript row + `response_model` mandate); `docs/backlog/M-01a-foundation-remediation.md`

---

## A-001 — Spec-set review consolidation (Flows 1-6 + Flow 13)

- **Date:** 2026-05-14
- **Author:** @abdurrehman-tahir
- **Affects:** `ARCHITECTURE.md` §0.1, §3.16, §3.17, §3.18, §3.19, §4.21, §6.19, §6.20, §6.21, §6.22, §7.21, §7.22, §8.20, §8.21, §8.22, §8.23, §9.3, §9.21, §9.22, §10.6, §11.19, §11.20, §11.21
- **Status:** approved

### What changed

Eighteen related decisions across the foundational architecture, locked during product review of feature specs Flow 1 through Flow 6 (and the new Flow 13 thin subscription spec):

1. **Personas (#9):** 4 named + 1 Custom slot (replaces v1's "4 + 2 TBD"). Custom persona uses LLM weekly batch summary per ARCH §8.20 — per-student, ~200-word description, prepended to system prompt. Per Q1 feedback.
2. **Disclaimer/ToS (#13):** English-only at launch with `__TODO__` markers for ur/sd/ps; not a production blocker except before Phase 6 (predictions). Per Q3 feedback.
3. **Legal review:** TODO entry — basic industry-standard ToS at launch. Per Q2 feedback.
4. **Data archival:** all data hot at launch; hot/warm/cold tiering deferred to TODO. Per Q4 feedback.
5. **Content Library (#7):** redefined as multi-tier (Platform / School / Personal) multi-source architecture. Privacy rules per uploader role explicitly locked: Curriculum always public to its tier; Admin reference uploads always public to school; Teacher reference uploads default PRIVATE with one-way Private→Public toggle; Student/Independent personal pools always private. Per Q6-Q10 feedback.
6. **Grade/Section/Subject restructure:** entire Flow 2 model redesigned around Grade (primary), Section (optional child), GradeSubjectOffering (Subject linked to Grade per session, teacher assigned here). Replaces v1 "Class" model. Per v3 Q11-Q13 feedback.
7. **Teacher capacity:** redefined as Grade-Subject assignment count (NOT student count). Default cap = 5, range [1, 20]. School Admin can override (audit-logged). Per v3 Q14 feedback.
8. **All 6 roles created at launch** (District Admin not skipped). Per Q8 feedback.
9. **Manual public signup (Path B) for independent users only.** School users via admin-invitation Path A only. Per Q21 feedback.
10. **Permission inheritance (§6.19):** `require_role(X)` means "X or higher within scope." Locked across all flows.
11. **Notification namespaces (§9.21):** 7 locked namespaces (`lectures`, `self_study`, `quiz`, `connections`, `content_library`, `system`, `account`). Per-feature boards + global aggregate panel UI model. Notifications cannot be turned off. Per Q13-Q17 feedback.
12. **One language per user platform-wide** (not per-channel). Per Q9 feedback.
13. **Independent users — separate-schema tenant model (§3.16):** dual Postgres schemas in same instance; dual Alembic heads per §4.21; cross-schema views for platform-shared tables.
14. **Subscription module (§3.17 + Flow 13):** schema-only at launch; Platform Admin tier CRUD active; District/School subscribe buttons show "Coming soon" modal; no Stripe code; placeholder env vars. Free for all at launch.
15. **Promotion workflow (§6.21):** Coordinator-initiates per-grade with manual exclusion list; School Admin approves; atomic Celery transaction with 5-retry. Grade 12 promotion triggers graduation cascade. Per Q18-Q23 feedback.
16. **Exam Framework engine (§3.19 + §8.21):** Platform-level, AI-generated study plans via Pattern-A agentic LLM. Quarterly refresh (`framework.refresh_quarterly`). Manual Platform Admin approval with 72hr SLA. Initial launch set: Matric Punjab + FSc Punjab + O-Level Cambridge + A-Level Cambridge. Per Q-EF1 through Q-EF10 feedback.
17. **Graduation lifecycle (Flow 4 v3 §3.9):** 6-month read-only school window with full Self-Study access, then atomic auto-migration to independent tenant with all learning data preserved. Configurable via `GRADUATION_GRACE_DAYS` env var (default 180). Linked parents auto-severed at migration.
18. **Multimodal question support (Flow 6 v2 Awais feedback):** hybrid widget #57 extended to accept image attachments (max 3 per question, 5 MB each, JPEG/PNG/WEBP). New upload profile `student_question_image` in §11.19. Vision-LLM routing in §8.22 — requests with `attached_images[]` route to Groq Llama-3.2-Vision; pure text routes to default model. Inherits to all flows using widget (Flow 5 wizard chat, Flow 7 review, Flow 8 self-study, Flow 11 group study).

### Why

Two-week intensive review rounds with product (Awais, Mufti, CXO layer) and technical (Hamza, Abd.) stakeholders. The v1 architecture was correct at the abstract level but had to be sharpened against concrete feature workflows in 7 spec drafts. Each item above resolves a specific ambiguity or product decision uncovered during spec drafting.

### What we considered before deciding

Documented in the per-spec change logs (`flow-N-*.md` v2/v3) and the consolidation ledger (retained and renamed `docs/feature-specs/_CHANGE_LOG.md`; this AMENDMENTS.md remains the canonical amendment record).

### Migration

No code migration needed — all changes are pre-Phase-1 (Hamza has not started implementation yet). T0 batch applies decisions to ARCHITECTURE.md + supporting docs + skills. Phase 1 development proceeds from the post-T0 state.

### What this DOES NOT change

- Existing STACK_LOCK: stack remains as locked. Voice path (faster-whisper + Piper/Edge-TTS/AI4Bharat), NATS JetStream, Authentik, etc. unchanged.
- Tenant isolation principles: still three-layer defense (router auth dep → repo filter → DB RLS). Independent schema is an additional layer, not a relaxation.
- Coaching-not-grading principle: AI never grades students/teachers. All scoring + rating surfaces preserve this.

### Related

- Original sections (pre-amendment baseline): §3 multi-tenancy, §4 DB patterns, §6 auth, §7 RAG, §8 LLM, §9 events, §10 jobs, §11 uploads
- Feature specs: `docs/feature-specs/flow-1-platform-setup.md` (v2), `flow-2-admin-coordinator-setup.md` (v3), `flow-3-teacher-onboarding.md` (v3), `flow-4-student-onboarding.md` (v3), `flow-5-teacher-creates-lecture.md` (v1), `flow-6-student-studies-lecture.md` (v2), `flow-13-subscriptions.md` (v1)
- Related PRs: T0 batch PR (this PR)

---

## Reverted amendments

(If an amendment is later reverted, move its full entry here with `Status: reverted` and an explanation of why.)

<!-- None yet. -->

---

**Last updated:** 2026-05-14
**Owner:** @abdurrehman-tahir
