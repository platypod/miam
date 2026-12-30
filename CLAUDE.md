# miam

What to eat, at home or outside, for several households. The design, with its reasons and
build order, is in the platypod repo: `docs/plans/food-app.md`. Step 1 is built.

| Layer | Choice |
|---|---|
| Backend | FastAPI, plain SQL through asyncpg |
| Database | PostgreSQL only: row-level security is part of the design |
| Frontend | Vue 3, TypeScript, Vite, installable web app |

## Rules that protect household separation

- **Get a connection only from `db.tx` or `household.tx()`.** `db.system_tx` is for sign-in,
  invitations and account administration. It cannot read household content: keep it so.
- **Household routes live under `/api/h/{household_id}`** and depend on `CurrentHousehold`, or
  `OwnedHousehold` for owner-only actions.
- **Every new table enables row-level security in its own migration.** A test checks it.
- **Every new route goes in `tests/test_separation.py`**, which fails until it is listed, then
  attacks it from another household.
- **An unknown item and someone else's item answer the same 404.** Beware of
  `ON CONFLICT DO NOTHING`: it says "done" for a row the caller must not know about.
- To make something shareable, add a nullable column to `share_grant` with a composite foreign
  key like `recipe_id`'s, so PostgreSQL itself checks who owns the item.
- Accounts are never matched by email between a login provider and local login.

## Other conventions

- Migrations are numbered SQL files, applied at startup by the owner role. Never edit one that
  has been released; add another.
- API errors are codes, translated in `frontend/src/i18n.ts`. French comes first; `en` has the
  same type, so a missing translation fails the build.
- Requests that change something need the `X-Miam: 1` header (protection against other sites).
- Miam may sit behind an access gate (Authelia in front of every request, on platypod). When
  the gate's login expires, `api.ts` sends the browser through `/api/auth/gate` and back. API
  calls therefore never follow redirects, and every 401 of ours carries a `detail`.
- Run one process: the sign-in rate limit is in memory.
- `make check` runs what CI runs.
