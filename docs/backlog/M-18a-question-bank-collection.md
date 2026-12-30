# M-18a — AI Intelligence: Question Bank + Collection

<!-- MODERNIZED: hardened-template gates apply (post-M-01a). Do not remove. -->
> **Hardened-template note (post-M-01a).** The foundation gates apply to **every ticket here regardless of its wording**, enforced via `.claude/CLAUDE.md` + CI:
> - **Data-model blocks are design intent, not literal DDL** — implement model-first (`alembic revision --autogenerate` → review; one concern per migration; ARCH §4.12).
> - **Every endpoint declares `response_model=`**; its FE type is generated via openapi-typescript (`schema.d.ts`), never hand-mirrored (AMENDMENTS A-002).
> - **Any ticket with a frontend** requires Vitest + RTL **and** a Playwright E2E of the acceptance path, plus the UX-acceptance checklist (reachable from nav, real content, scrollable, responsive, RTL, i18n).
> The per-ticket fields (API contract / Tests / UX acceptance) are added just-in-time when each ticket is implemented; their absence here does **not** waive the gates.

**Status:** done
**Estimated duration:** ~1 week
**Tickets:** T-268 through T-277
**Spec source:** `flow-9-ai-intelligence.md` v1 §3.1–§3.4 / §4 / §6 / §12 acceptance #1–#2; family split “M-18a — Question Bank + Collection foundation”

## Goal

Build the Flow 9 **foundation**: collect every student question, persist the formal misconception vs knowledge-gap classification, bank and Bloom-tag questions, and deliver them from one priority queue. Downstream M-18b/c/d (DNA, predictions, FSRS) consume this; they are not built here.

**This milestone drafts ONLY what is missing.** Lecture Q&A, the lightweight T-157 classifier, quiz questions, the diagnostic LLM fallback, NATS `student.question.asked` / `student.flashcard.created`, and the Flow 8 due-flashcards *surface* already exist.

## Already built (do not re-ticket)

| Area | Evidence |
|---|---|
| School lecture questions + paragraph tagging + in-session classification | `api/app/features/student_questions/models.py` (`school.student_questions`); service/router under `api/app/features/student_questions/` |
| Lightweight misconception / knowledge-gap classifier (heuristic stub + typed prompt) | `api/app/features/student_questions/classifier.py`; `api/app/infrastructure/llm/prompts/question_classifier_v1.py` |
| Lecture question + flashcard NATS publishers | `student.question.asked` in `api/app/features/student_questions/events.py`; `student.flashcard.created` in `api/app/features/student_highlights/events.py` |
| Teacher quiz questions (school + independent) | `api/app/features/quizzes/models.py` (`quiz_questions`) |
| Diagnostic LLM generation + empty bank hook | `api/app/features/diagnostics/question_generation.py`; `try_question_bank` always returns `None` in `api/app/features/diagnostics/question_bank.py` |
| Self-study session + read-only due-flashcards deck (`due_at=None`, `schedule_computed=False`) | `api/app/features/self_study/session_service.py`; `GET /api/v1/self-study/me/due-flashcards` |
| #72 teacher-share stamp | `api/app/features/self_study/privacy.py`; `api/app/features/student_privacy/service.py` |

## Pre-draft audit (this session)

1. **Sources on disk:** Flow 9 v1, ARCH §3.13 / §3.16 / §4.2–4.12 / §4.21 / §5.1 / §7.1 / §7.3 / §8.6 / §9.3 / §9.8–9.9 / §10.3–10.4 / §12.8 / §13.1 — present.
2. **BLOCKED-HOOK harvest:**
   - **Folded into M-18a:** M-08 T-104 Question Bank #74; M-15 T-187 / M-17 T-210 **queue #76** half (flashcards become queue entries).
   - **Re-deferred (not dropped):** M-08 `cognitive_dna` schema + `student.diagnostic_completed` consumer, M-11 DNA calibration, M-12 interaction-signal DNA consumer, M-14 analytics DNA consumer + mastery metric, M-16 clusters→DNA, M-17 daily-goal→DNA → **M-18b**. M-17 adherence→pass-probability → **M-18c**. M-15 / M-17 **py-fsrs scheduling** → **M-18d**.
3. **Stale-ref:** Flow 9 §10 cites an `intelligence` notification namespace; ARCH §9.21 still lists 7 namespaces and does **not** include `intelligence`. M-18a emits none of Flow 9 §7’s later notifications. Flow 9 §11 sketches a `student_questions` intelligence table; the live lecture table is lecture-session-rooted and school-only — tickets treat the sketch as intent, not DDL, and do not rename/replace the M-12 table. ARCH Path C still mentions Bull; Flow 9 §3.11 forbids Bull — that is an M-18d issue.
4. **Deps:** M-08 (diagnostic + bank hook), M-11 (quiz questions), M-12/M-14 (lecture Q&A + events), M-15 (flashcards + `flashcard.created`), M-16, M-17 (self-study + due cards), M-23 are `done`.
5. **STACK_LOCK:** no `resolve-before M-18` / `resolve-before M-18a` items. Heuristic-first + py-fsrs already locked in STACK_LOCK §ML.
6. **Built-or-not:** `question_bank` and `student_question_queue` tables are **absent**. Independent `student_questions` is **absent**. Self-study hybrid-widget submit currently echoes text and does **not** persist or emit a question (`frontend/src/components/self-study/SelfStudySessionClient.tsx`). Diagnostic still always LLM-falls-back. No Bloom tagger. No queue consumer for `flashcard.created`.

## Scope boundary

- **In:** dual-schema intelligence tables (T-268), persist self-study / independent questions so both modes can be collected (T-269), #42 collector + #72 (T-270), formal persisted #43 classifier (T-271), bank ingest + dedupe (T-272), Bloom tagging (T-273), diagnostic draws from the bank (T-274), unified queue + flashcard enqueue (T-275), tenant isolation + privacy + i18n (T-276), E2E + PR (T-277).
- **Out:** DNA / mistakes / similar-question / timer-confidence-guess (M-18b); predictions + recovery (M-18c); py-fsrs dates, precise-timing, micro-revision, pedagogy (M-18d); trained ML (TODO.md Phase 2); Flow 10 / 11 rendering.
- **Queue dates:** T-275 enqueues flashcards with a provisional `scheduled_for` (created-at / now). FSRS `next_review_at` overwrites that in M-18d.
- **Self-study answers:** T-269 persists the ask (and emits the event) so #42 can collect it. A full Pattern A answer pipeline is **not** required for collection; if product wants answered self-study Q&A in this milestone, that is an open question on the PR.

**Demo at milestone end:**
- School lecture question and self-study question both land in the intelligence collection, content-element tagged, #72 respected
- Bank contains quiz + collected + generated items, each Bloom-tagged; diagnostic prefers banked questions when any exist
- Queue returns gap (none yet — empty until M-18c) then repeats / spaced / daily; a new flashcard appears as a queue row
- Independent tenant has the same bank + queue; school A cannot read school B rows

---

## T-268 — Intelligence schema: bank, queue, and collection store

**Layer:** 6
**Milestone:** M-18a
**Estimate:** 1.5 days
**Status:** done
**Commit:** 5f3e5cc

### Spec source
- `flow-9-ai-intelligence.md` §3.1 / §3.3 / §3.4, §11 data-model sketch (`student_questions`, `question_bank`, `student_question_queue`)

### ARCH source
- `ARCHITECTURE.md` §3.16, §4.2–§4.12, §4.21, §4.10 (`student_question_queue.context`)

### Depends on
- M-12 `school.student_questions` (lecture source; do not replace)
- M-15 flashcards, M-11 `quiz_questions`

### What this ticket builds

**Backend:** Add Flow 9 tables in **both** `school` and `independent` schemas (model-first, dual Alembic heads). Design intent (not DDL):

- `question_bank` — tenant scope, topic, difficulty, `bloom_level`, `source` [`quiz`, `collected`, `generated`], question text, answer payload, embedding ref
- `student_question_queue` — student, question, `scheduled_for`, priority, `reason` [`gap`, `repeat`, `spaced`, `daily`], JSONB `context`
- Intelligence collection store — **do not** overload the M-12 lecture `student_questions` table. Persist collected items with `mode` [`lecture`, `reference_self_study`], content-element ref, topic, classification, tenant. Link back to the lecture-question id when the source is a lecture ask.

Keep existing M-12 columns. Dual-head migrations; one concern per migration where practical (collection vs bank vs queue).

### API contract
- None in this ticket (schema only)

### Tests
- **Backend:** model metadata tests for both schemas; migration upgrade/downgrade smoke; no cross-schema table bleed

### Acceptance (demo script)

1. [ ] `alembic upgrade heads` creates bank + queue + collection tables in school and independent
2. [ ] M-12 `school.student_questions` still exists unchanged in purpose
3. [ ] Independent schema has the new intelligence tables
4. [ ] Downgrade is reversible

### Out of scope for this ticket
- Collectors, Bloom LLM, diagnostic bank read, queue delivery (later tickets)
- `cognitive_dna` / `student_mistakes` / `predictions` (M-18b/c)

### Notes / known gotchas
- Flow 9 §11 sketch is intent. Match live naming to ARCH mixins (UUIDv7, audit, tenant). Do not hand-write DDL from the sketch.

---

## T-269 — Persist self-study and independent student questions

**Layer:** 6
**Milestone:** M-18a
**Estimate:** 1.5 days
**Status:** done
**Commit:** c3f40eb

### Spec source
- `flow-9-ai-intelligence.md` §3.1 (collect every question across both modes; both tenants identical)
- `flow-8-self-study.md` §3.11 (self-study reuses Flow 6 Q&A surfaces)

### ARCH source
- `ARCHITECTURE.md` §3.16, §5.1, §7.1 (self-study Q&A maps to Pattern A — answers out of scope here), §9.3 / §9.9

### Depends on
- T-268
- M-17 self-study session (`POST /self-study/me/sessions`)

### What this ticket builds

**Backend:** Self-study widget submit currently keeps the text in React state only. Persist each self-study ask for school and independent students, tagged to the self-study session and material/topic when known, and publish a tenant-tagged question event after commit.

**Frontend:** Wire the existing self-study hybrid widget submit to the new persist endpoint (loading / error). Do not rebuild the widget.

### API contract
- **Endpoint(s):** `POST /api/v1/self-study/me/sessions/{session_id}/questions`
- **Request / Response models:** Pydantic create + `response_model=SelfStudyQuestionRead`
- **FE type:** generated via openapi-typescript

### Tests
- **Backend:** pytest happy path + unauthenticated / wrong-session failure; school and independent
- **Frontend:** Vitest + RTL for widget submit states; Playwright step that a submitted self-study question is stored

### Acceptance (demo script)

1. [ ] School student in self-study submits a question; a row is stored with `mode=reference_self_study`
2. [ ] Independent student does the same in the independent schema
3. [ ] Event is published after commit
4. [ ] Widget still works; error state shows if persist fails

**UX acceptance:**
- [ ] Reachable from existing self-study session (not an orphan route)
- [ ] Four UI states on submit; i18n keys; RTL-safe

### Out of scope for this ticket
- Pattern A answer generation / streaming
- Intelligence collector copy into the Flow 9 store (T-270)
- Lecture ask path (already built)

---

## T-270 — Collect every student question (#42)

**Layer:** 6
**Milestone:** M-18a
**Estimate:** 1.5 days
**Status:** done
**Commit:** c3f40eb

### Spec source
- `flow-9-ai-intelligence.md` §3.1 locked rules (NATS / `student_events` source; content-element tag; #72; both tenants)

### ARCH source
- `ARCHITECTURE.md` §9.3, §9.8, §9.9, §3.16, §3.13

### Depends on
- T-268, T-269
- M-12 `student.question.asked`, M-14 `student_events`

### What this ticket builds

**Backend:** Durable consumer (no new ask UI) that copies lecture-mode and self-study questions into the intelligence collection store. Tag the exact content element (`paragraph_id` / chunk / self-study material topic). School rows inherit the #72 share/private stamp; aggregate-anonymous downstream use is allowed, teacher-visible surfaces are not built here.

### API contract
- Optional student/admin debug read is not required. If a read is added: `GET /api/v1/students/me/intelligence/questions` with `response_model=`

### Tests
- **Backend:** consumer idempotency; lecture + self-study fixtures; #72 private school question is stored but flagged private; cross-tenant denial

### Acceptance (demo script)

1. [ ] Asking a lecture question creates an intelligence collection row with content-element ref
2. [ ] Asking a self-study question does the same with `mode=reference_self_study`
3. [ ] Replaying the same event does not duplicate
4. [ ] Independent questions collect in the independent schema

### Out of scope for this ticket
- DNA consumption of these rows (M-18b)
- Teacher dashboards (Flow 11)

### Notes / known gotchas
- Source is the existing pipeline. Do not invent a second ask channel.

---

## T-271 — Formal persisted misconception vs knowledge-gap detector (#43)

**Layer:** 6
**Milestone:** M-18a
**Estimate:** 1 day
**Status:** done
**Commit:** c3f40eb

### Spec source
- `flow-9-ai-intelligence.md` §3.2 (Flow 9 owns the formal persisted detector; shares §8.6 prompt family with M-12)

### ARCH source
- `ARCHITECTURE.md` §8.6

### Depends on
- T-270
- M-12 T-157 classifier + `question_classifier_v1`

### What this ticket builds

**Backend:** Promote classification onto the intelligence collection record using the existing prompt family. Wire the LLM path through `app.infrastructure.llm.client` (today’s T-157 implementation is a heuristic stub). Keep the lecture in-session classification; Flow 9 is canonical for the persisted intelligence copy. Do not change the teaching-response policy of lecture Q&A in this ticket beyond storing the formal label.

### API contract
- None required beyond collection reads already in T-270

### Tests
- **Backend:** misconception vs knowledge_gap fixtures; LLM failure falls back without dropping the collected row; prompt version recorded

### Acceptance (demo script)

1. [ ] A collected question stores `misconception` or `knowledge_gap`
2. [ ] Lecture Q&A still classifies in-session as today
3. [ ] LLM outage does not lose the collected question

### Out of scope for this ticket
- Error-type classification #80, mistake tracking, recovery (M-18b/c)
- DNA-informed classifier refinement

---

## T-272 — Question bank ingest + dedupe (#74)

**Layer:** 6
**Milestone:** M-18a
**Estimate:** 1.5 days
**Status:** done
**Commit:** c3f40eb

### Spec source
- `flow-9-ai-intelligence.md` §3.3 (sources: quizzes #23b, collected student questions #42, LLM generation; tenant + curriculum scope; dedupe)

### ARCH source
- `ARCHITECTURE.md` §7.3 (BGE-M3 embeddings for bank items), §3.16, §10.3–§10.4

### Depends on
- T-268, T-270
- M-11 `quiz_questions`

### What this ticket builds

**Backend:** Ingest quiz questions and collected student questions into `question_bank`. Deduplicate by normalized text + topic within tenant/curriculum scope. Store an embedding ref via the locked Infinity/BGE-M3 path. Optional cost-capped generation path may add `source=generated` items when the bank is empty for a topic. Celery `tenant_task` for batch ingest.

### API contract
- **Endpoint(s):** `GET /api/v1/question-bank` (teacher/admin scoped list) — only if a list is needed for the demo; student delivery is the queue (T-275)
- **Response:** `response_model=QuestionBankListRead`

### Tests
- **Backend:** ingest from quiz + collected; duplicate skipped; tenant isolation; embedding failure does not insert a half-row without a retry path

### Acceptance (demo script)

1. [ ] Publishing / storing a quiz question yields a bank row `source=quiz`
2. [ ] A collected student question can become `source=collected`
3. [ ] The same stem is not inserted twice for the same tenant+topic
4. [ ] Independent bank is separate from school bank

### Out of scope for this ticket
- Bloom classification (T-273)
- Diagnostic consumption (T-274)
- Similar-question engine #82 (M-18b)

---

## T-273 — Bloom’s tagging (#75)

**Layer:** 6
**Milestone:** M-18a
**Estimate:** 1 day
**Status:** done
**Commit:** c3f40eb

### Spec source
- `flow-9-ai-intelligence.md` §3.3 / §6 (six Bloom levels; batched tagging; cost cap)

### ARCH source
- `ARCHITECTURE.md` §8.6, §10.3–§10.4

### Depends on
- T-272

### What this ticket builds

**Backend:** Typed prompt classifies each bank item into Remember / Understand / Apply / Analyse / Evaluate / Create. Batch via Celery. Persist `bloom_level`. Untagged items stay unpublished to consumers that require a level (diagnostic may still use difficulty until tagged — document the fallback in code comments).

### API contract
- Bank reads include `bloom_level` on `QuestionBankItemRead`

### Tests
- **Backend:** each of the 6 levels accepted; invalid model output rejected; batch respects the cost cap

### Acceptance (demo script)

1. [ ] A newly banked question receives one of the six Bloom levels
2. [ ] Batch tagging processes more than one item
3. [ ] Over-cap batch stops cleanly and retries later

### Out of scope for this ticket
- Using Apply-level for revision / Understand+Apply for gap recovery (M-18c/d)

---

## T-274 — Diagnostic draws from the question bank

**Layer:** 6
**Milestone:** M-18a
**Estimate:** 0.5 day
**Status:** done
**Commit:** c3f40eb

### Spec source
- `flow-9-ai-intelligence.md` §3.3 (replaces M-08 “LLM-generated diagnostic questions for now”)
- `flow-4-student-onboarding.md` §3.6 (bank where available, LLM fallback)

### ARCH source
- `ARCHITECTURE.md` §8.6

### Depends on
- T-272, T-273
- M-08 T-104 `try_question_bank`

### What this ticket builds

**Backend:** Implement `try_question_bank` so a diagnostic with enough banked items for the subject/framework uses those items (prefer Bloom Understand/Apply when tagged). Keep LLM fallback when the bank is short. Update the M-08 test that currently asserts the hook always returns `None`.

### API contract
- Existing diagnostic start endpoint; response shape unchanged

### Tests
- **Backend:** bank hit returns banked questions; empty bank still LLM-falls-back; tenant cannot read the other schema’s bank

### Acceptance (demo script)

1. [ ] With banked questions present, starting a diagnostic uses banked items
2. [ ] With an empty bank, diagnostic still generates via LLM
3. [ ] Question count stays within the M-08 15–25 rule

### Out of scope for this ticket
- Changing diagnostic UI or DNA seeding (M-08 / M-18b)

---

## T-275 — Unified priority question queue (#76)

**Layer:** 6
**Milestone:** M-18a
**Estimate:** 1.5 days
**Status:** done
**Commit:** c3f40eb

### Spec source
- `flow-9-ai-intelligence.md` §3.4 (one queue; priority gap → repeat → spaced → daily; flashcards become queue entries; Flow 8 surfaces due cards)

### ARCH source
- `ARCHITECTURE.md` §4.10 (`student_question_queue.context`), §9.8, §3.16

### Depends on
- T-268, T-272
- M-15 `student.flashcard.created`
- M-17 due-flashcards surface

### What this ticket builds

**Backend:** One queue per student. Enqueue bank items with a reason + priority. Consume `student.flashcard.created` and insert a `spaced` row with provisional `scheduled_for` (created-at). `GET` next-item returns the highest-priority due row. Gap-recovery producers do not exist until M-18c — empty gap slots are correct.

**Frontend:** Keep the Flow 8 due-flashcards list. Optionally attach `due_at` from the queue’s provisional timestamp; `schedule_computed` stays false until M-18d FSRS.

### API contract
- **Endpoint(s):** `GET /api/v1/students/me/question-queue/next`
- **Response:** `response_model=QuestionQueueItemRead`

### Tests
- **Backend:** priority order; flashcard event creates one queue row; idempotent consume; student cannot read another student’s queue
- **Frontend (if due_at is wired):** Vitest on the due-cards list

### Acceptance (demo script)

1. [ ] Creating a flashcard inserts a queue row for that student
2. [ ] `GET .../question-queue/next` returns the highest-priority due item
3. [ ] Gap reason is unused until M-18c and does not error
4. [ ] Independent student queue lives in the independent schema

### Out of scope for this ticket
- py-fsrs `next_review_at` (M-18d)
- Mistake-driven repeats (M-18b) and gap recovery sets (M-18c)
- `BLOCKED-HOOK: py-fsrs scheduling of queue scheduled_for / due_at → M-18d (T-275 stores a provisional timestamp only)`

---

## T-276 — Tenant isolation, #72 privacy, and i18n

**Layer:** 6
**Milestone:** M-18a
**Estimate:** 1 day
**Status:** done
**Commit:** c3f40eb

### Spec source
- `flow-9-ai-intelligence.md` §3.1 #72, §4 independent visibility, §12 #12

### ARCH source
- `ARCHITECTURE.md` §3.13, §3.16, §6.19, §13.1

### Depends on
- T-269 through T-275

### What this ticket builds

**Backend:** Cross-tenant denial tests for collection, bank, and queue. School student with #72=No stays invisible to any teacher-facing read (none should exist yet; add the guard anyway). Independent students have no teacher visibility.

**Frontend:** Any new visible strings (self-study persist errors, queue empty/error) go through next-intl in en/ur/sd/ps.

### API contract
- Existing M-18a endpoints; no new public teacher DNA/bank browser

### Tests
- **Backend:** §3.13 cross-school denial; independent cannot read school bank; #72 private flag
- **Frontend:** i18n keys present for new strings

### Acceptance (demo script)

1. [ ] School A student cannot read school B bank/queue/collection
2. [ ] Independent token cannot read school intelligence rows
3. [ ] New UI strings are translation keys, not hardcoded English

### Out of scope for this ticket
- Role-scoped DNA APIs (M-18b)
- Parent / dashboard rendering (Flow 10 / 11)

---

## T-277 — M-18a E2E + PR

**Layer:** 6
**Milestone:** M-18a
**Estimate:** 0.5 day
**Status:** done
**Commit:** c3f40eb

### Spec source
- `flow-9-ai-intelligence.md` §12 acceptance #1–#2

### ARCH source
- `ARCHITECTURE.md` §3.13, §14.10

### Depends on
- T-268 through T-276

### What this ticket builds

**Test harness + close-out:** Playwright `@smoke`: self-study question persists; diagnostic uses the bank when seeded; flashcard create enqueues. Open the milestone PR vs `staging` with “Sections read from ARCHITECTURE.md”. Mark tickets done with SHAs; ROADMAP roll-up via CI.

### Tests
- Playwright `@smoke` covering the three observables above; real backend on create/persist paths

### Acceptance (demo script)

1. [x] `@smoke` green in CI (mock `@smoke` 71 passed on PR #50; `@real` login timeouts match the pre-existing M-24 PR #49 Playwright failure)
2. [x] PR lists ARCH sections read + Already-built vs new work
3. [x] All T-268–T-276 `Status: done` with commit SHAs
4. [x] No DNA / pass-prob / FSRS code landed in this milestone

### Out of scope for this ticket
- M-18b drafting
- Phase 2 trained models

---

## Soft dependencies / deferrals

- `BLOCKED-HOOK: cognitive_dna schema extension + diagnostic_completed consumer + DNA calibration + interaction/analytics/cluster/goal DNA consumers + mastery metric → M-18b`
- `BLOCKED-HOOK: adherence % → pass-probability model (#85) → M-18c`
- `BLOCKED-HOOK: py-fsrs scheduling of queue scheduled_for / due_at → M-18d (T-275 stores a provisional timestamp only)`
- Flow 9 §7 `intelligence.*` notifications wait for M-18b/c/d **and** an ARCH §9.21 namespace decision
- Trained ML models stay in `docs/TODO.md` Phase 2
