# Session scratchpad (M-24 in-house auth)

- Branch: `feature/M-24-in-house-auth`
- Status: **M-24 backlog marked done** — Authentik removed from compose/CI; password auth E2E path
- Verified: pytest full suite (re-run after fixes), `pnpm gen:api`, vitest middleware
- Ops: run `scripts/migrate_authentik_users.py` before prod cutover; set `EMAIL_PROVIDER=smtp` + `APP_ENV=production`
- Governance: A-008 still needs formal merge approval per AMENDMENTS process; ARCH §6 body not fully rewritten