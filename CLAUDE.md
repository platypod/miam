# miam

What to eat, at home or outside, for several households. The design, with its reasons and
build order, is in the platypod repo: `docs/plans/food-app.md`. All 8 steps are built.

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

## Reading ingredients

- `src/ingredients.py` reads a line; the foods are in `src/data/foods.csv` (`fr;en;aisle;aliases`).
  A food's id is made from its French name: never rename one, recipes point to it.
- **It must flag what it does not know rather than guess.** Do not make two foods one because
  they are close: a shopping list would buy the wrong thing.
- `tests/data/ingredient_lines.csv` holds checked readings. The reader has been tuned on them,
  so its score there means nothing: measure on new lines.
- `raw` is what people see. Everything else on the line is our reading of it.

## Pages downloaded for a user

- Only through `fetch.py`. It refuses private addresses at connection time, so that a
  link cannot reach the machines around the server.

## Places

- `osm_place` is a copy of public data, replaced every week by `osm.py`. A saved `place` has
  its own copy of the facts, so it survives a place that leaves OpenStreetMap.
- **Closed days are the only thing a household writes that all others read.** They hang on the
  OpenStreetMap number, never on a household, and nothing records or tells who wrote them. Do not
  add a free text to them: it would be a way to publish. `hours.py` puts them over the usual hours.
- **Bound every search in opening hours**: `next_change()` takes seconds on a place that never
  closes, and the whole server waits.
- **A guess is not a closure.** `habits.py` expects past closed days again (`maybe_closed`, with the
  years). It is computed when read, never stored, and never changes `open`.
- **Unknown is not closed.** `open` is true, false or null, and the screens say "unknown".
- **Visits and dishes are never shared**, even when their place is. A dish hangs on a visit, or
  directly on a place (a score and a note, no visit): read both.
- A place found by name only is marked `guessed`: people must be able to see it and refuse it.
- OpenStreetMap's tile rules: credit always visible, a Referer sent, nothing downloaded in
  advance or kept for offline use.

## Week, shopping list and offline use

- Changes go through `POST /week/sync` as small actions with an id, applied once
  (`applied_change`). A phone may send them late or twice. Each touches one thing, so that a
  tick and an edit both survive.
- `frontend/src/changes.ts` mirrors `_apply` in `src/api/week.py`: change both together. A new
  kind of change must be harmless when its target is gone.
- One bad change is refused alone. Never answer with an error for the whole batch: the phone
  would send it again for ever.
- Ids made by phones are unique per household only, so the household is part of every key.
- After committing a change to the week or the list, call `live.changed()`. It says that
  something changed, never what.
- What the phone keeps goes through `store.ts`, under the account's id, and is erased at
  sign-out. Unsent changes are never dropped to make room.

- `usual_item` is what a household buys: one line per food (or per name when no food was read),
  with its last wording. The common items are in `frontend/src/usual.ts`.

## Public recipes

- `public_recipe` is common data written by the server, like `osm_place`: no household in it, and
  nothing records who looked. "Keep" makes an ordinary recipe of the household.
- **Read a source only if its licence or terms allow it**, slowly, under our own name, and show its
  credit on every recipe. mangerbouger.fr allows short extracts: never store its steps.
- A page we do not understand is skipped, never half read. A source that suddenly shrinks is
  taken as broken, and the old copy stays.
- Their ids come from the source and its reference, so they survive a new reading.

## Lists people browse

- Meal ideas, Places and both Discover pages stay mounted while a detail is open (`KeepAlive` in `App.vue`), so that
  "back" finds the same list. `browsing.ts` decides when to read again. Going back to the ideas
  reads the profiles again, and the list with them if they changed: allergies are never stale.

## Stock

- `src/data/keeping.csv` says where a food goes and for how many days, by food or by
  `aisle:`. No number means it lasts: no date, and never two lines for it.
- **The amount a plan needs is not the amount people buy.** Only what a person wrote becomes a
  quantity. A null quantity means "there is some".
- `frontend/src/cooking.ts` proposes what a recipe used up; a person always confirms.
- Never offer to extend the date of meat, fish or leftovers, nor to freeze thawed food again.

## Allergies, suggestions and votes

- **Never write "safe" or "no allergen".** `diet.py` answers contains, check or not_found, and a
  line we cannot read is always "check". Verdicts are never cached: an old one is a wrong one.
- `src/data/contents.csv` says what each food contains and may contain. A test fails when a food
  of `foods.csv` is missing there. Look at the food's aliases too: "huile" is also peanut oil.
- **The title counts too**: lists forget the obvious ("Gâteau aux noix" without the walnuts).
- The filters of the ideas page may put aside tastes and diets, **never allergies**.
- Suggestions (`suggest.py`) are points with reasons. A new rule needs its weight in `WEIGHTS`
  and its texts under `tonight.why` and `tonight.rule`.
- Profiles are health information: never shared, never in a vote, never in an address or a log.
- **A vote link opens one vote.** Use `db.vote_tx`, where PostgreSQL shows nothing else. Voters
  get titles and totals, not who refused. `/vote` must not call any other route: it may be the
  only page open to people outside an access gate.

## Nutrition, seasons and closures

- Sources, licences and changes made: `src/data/README.md`. Keep the credits there.
- **An unknown value is empty, never a neighbour's.** `nutrition.py` names what it could not
  weigh and gives no figure past a third of the recipe. A new food needs a line in
  `nutrition.csv`; a test fails otherwise.
- Dry and cooked legumes, rice and pasta have their own lines (`, sec` and `, cuit`).
- `business` holds public facts and never says who follows them. The background job sees only
  what `sirets_to_check()` returns; do not give `system_tx` access to `place`.
- **"May have closed", never "closed"**, and never delete a place. Alerts are computed when read;
  `place.alert_seen` keeps the one people answered.

## Photos

- Always re-encoded by `photos.py`, which also removes the position a phone writes in them.
- Files live in `DATA_DIR/photos/<household>/`; who may see one is decided by the database.

## Limits, backups

- `main.py` refuses a body over 20 kB from anyone signed out, before reading it, and over 1 MB
  otherwise. JSON takes about 45 times its size in memory. A route that needs more goes in `LARGER`.
- Someone who stops being an owner, or is disabled, loses the invitations they made.
- Never log an address that carries a search or a position (`httpx` logs are off for that).
- `scripts/restore.sh` restores beside the current database, then swaps. Never `--clean` over it:
  tables from newer migrations would stay, and the migration would fail at startup.

## Words and looks

- Labels are neutral, never chatty: "Idées de repas", not "On mange quoi ?". Buttons say the
  action ("Choisir"). French uses "vous".
- Colours come from the variables in `style.css` only. A new palette goes there, in `look.ts`, in
  the migration's CHECK and in `auth.py`; `look.test.ts` checks that it can be read.

## Other conventions

- Migrations are numbered SQL files, applied at startup by the owner role. Never edit one that
  has been released; add another.
- API errors are codes, translated in `frontend/src/i18n.ts`. French comes first; `en` has the
  same type, so a missing translation fails the build.
- Requests that change something need the `X-Miam: 1` header (protection against other sites).
- Miam may sit behind an access gate (Authelia in front of every request, on platypod). When
  the gate's login expires, `api.ts` sends the browser through `/api/auth/gate` and back. API
  calls therefore never follow redirects, and every 401 of ours carries a `detail`.
- Run one process: the sign-in rate limit and the live updates are in memory.
- `make check` runs what CI runs.

## Websites of restaurants

- `src/sites.py` reads, `src/site_checks.py` fetches and stores. The reading always runs in a
  separate process with a time limit and no secrets: a page can be made to hang a pattern.
- When a page is unclear, give no hours. A wrong "open" costs more than "unknown".
- `site` and `site_notice` are common to all households: never store who follows a site.
- A new wording to support comes with a case in `tests/test_sites.py`, with an invented text.
