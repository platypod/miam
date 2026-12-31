# Miam

What to eat, at home or outside, for several households. Self-hosted, phone first,
in French and English.

**Status: every planned feature is built, and it is young.** Keep [backups](#backups). The
reasons behind the choices are in
[the design](https://github.com/platypod/platypod/blob/main/docs/plans/food-app.md).

## Run it

You need Docker with Compose, and nothing else.

```sh
git clone https://github.com/platypod/miam.git && cd miam
cp .env.example .env    # then fill in the three secrets
docker compose up -d --wait
docker compose logs app | grep "setup code"
```

Open <http://localhost:8080> and create the first administrator with that code.

**On phones, use HTTPS.** Installing the app, offline use and the position all need it. Put a
reverse proxy with a certificate (Caddy, Traefik, nginx...) in front of port 8080, set
`PUBLIC_URL` to the address people type, and run `docker compose up -d` again. The proxy must
not buffer `/api/h/*/week/events`, which carries live updates.

**To update:** back up, then `git pull`, `docker compose up -d --build --wait`. The database is
upgraded at startup. Going back to an older version means restoring the backup.

To sign in through a provider such as Authelia instead, fill in the `OIDC_` settings
in `.env`. Local accounts are then turned off, and people who already had one start
again with a new account: the two are never linked by email.

**Already have a PostgreSQL?** Create a database and two roles: one that owns the
database, one that owns nothing. Set `DATABASE_OWNER_URL` and `DATABASE_URL` to them.
Miam refuses to start if the second one could bypass household separation.

## How households work

- Everything belongs to one household. A person can be in several.
- **Invite a member** (Settings, Household): they see and change everything in the household.
- **Link another household**: nothing is visible until you share a recipe or a place
  with it.
  A share is read-only. The other household can keep its own copy, which stays after
  you stop sharing.
- Administrators manage accounts. They see nothing inside other households.

## Recipes

- **Import by link** from most recipe sites, or from the phone's Share menu (Android). You
  check the result before saving.
- **Ingredients are read, not only stored**: quantity, unit and food, in French first. About
  nine lines in ten are read right. A line Miam does not understand is marked, and your
  correction is remembered for the household.
- Change the number of servings, search by title, tag or ingredient, and cook step by step
  with timers and the screen kept on. Leave that page open for a timer to ring.
- **What is in season**, in France: a filter, and a note on each recipe.
- **Nutrition per serving**, an estimate from raw ingredients and usual weights. Lines Miam
  cannot weigh are named, and past a third of the recipe it gives no figure. Not health advice.

### Discover

The *Discover* tab offers public recipes, to preview and copy among yours. They are filtered for
your household's allergies and diets, with the same filters as the meal ideas. Miam reads three French sources and keeps them for a month:

| Source | Licence |
|---|---|
| [Livre de cuisine](https://fr.wikibooks.org/wiki/Livre_de_cuisine), Wikibooks | CC BY-SA 4.0 |
| [Recettes de chefs](https://www.data.gouv.fr/), METRO France | Licence Ouverte 2.0 |
| [La fabrique à menus](https://www.mangerbouger.fr/manger-mieux/la-fabrique-a-menus), Santé publique France | all rights reserved; non-commercial use, short extracts with credit |

For the last one, Miam keeps only the title, ingredients, times and link, and reads the steps when
you add the recipe. The first reading takes a few hours, on purpose, to go easy on the site.
Choose the sources with `RECIPE_SOURCES` (`wikibooks,metro,mangerbouger`; empty for none).
Other sites do not allow such a copy: Miam links to their search page, and imports the recipe
whose link you give it.

## Places to eat

- **Discover** what is around you or an address: distance, type, cuisine, diet, open now.
  When opening hours are unknown, Miam says so.
- **Save** a place by name, by map link (Google Maps, Apple Maps, OpenStreetMap), from the
  Share menu, or by tapping the map.
- **Import** a Google Takeout file or a Mapstr export. You review the list first. Google's
  lists hold no positions, so those places are found by name: check the town.
- **Search by name**, nearest first, in Places and in Discover: for a restaurant someone
  recommended. Add the town to look elsewhere. Distance, kind, cuisines, open now and vegetarian
  or vegan filter both searches; Miam says when they hide a match.
- **Opinions**: a score and a note on a place or on one of its dishes, saved as you tap. Detailed
  visits, with the date, people, prices and photos, are optional. Sharing a place shows its score
  and note, never its dishes or visits.
- **Cook that dish**: link a dish eaten outside to one of your recipes, or add one. It then
  comes up in the suggestions until you cook it.
- **Closures to expect**: past closed days are kept, and Miam says "maybe closed" at the same time
  of the year for the next three years. It never counts such a place as closed.
- **Closed days**: holidays, works, a bank holiday. Anyone adds them on a place, and it then
  counts as closed: in the lists, the suggestions and the week. On a place known to
  OpenStreetMap, **every household on the server sees them**, without knowing who wrote them,
  and can delete a wrong one. A place typed in by hand keeps them between those who see it.
- **Closure alerts** (France): Miam compares your places with the company register every week,
  and with OpenStreetMap. It says "maybe closed", since a change of owner looks the same, and
  leaves the place out of the suggestions until you answer "still open". A place without a
  company number can be matched by hand.

Discovery covers **France**. The places come from
[OpenStreetMap](https://www.openstreetmap.org/copyright) (ODbL), through an
[open export](https://public.opendatasoft.com/explore/dataset/osm-france-food-service/)
downloaded once a week. Addresses come from the French
[Géoplateforme](https://geoservices.ign.fr/). No key is needed.

**What leaves your server:** searches for an address, and the position of a place you open or save,
go to the Géoplateforme. Map images are loaded by the browser from OpenStreetMap, which
therefore sees the area you look at. The company register receives the numbers of the
establishments you follow, and a place's position when you search for it there. The map server can be changed in `.env`, the
address service with `GEOCODER_URL`.

## Week and shopping

- **Plan** recipes, places, leftovers or a few words, for lunch and dinner.
- **Fill the list from the plan**: amounts are added up, sorted by aisle, and you untick what
  you already have. Remove a meal or change its servings, and the list follows, except for
  what is already bought. Weights and volumes add up; "200 g" and "2 jars" stay side by side.
- **Everyone sees changes at once**, and it all **works without a network**: the week, its
  recipes and the list. Changes made offline are sent when Miam is open and the network is
  back. If one person ticks an item while another rewords it, both changes are kept.
- Neither the plan, the list nor the stock can be shared with another household.

What you bought before is suggested first on the list, then common items. Tap one to add it.

Offline use needs HTTPS. Signing out erases what the phone kept.

## Supplies

A stock that asks for little, and never claims to be exact:

- **Ticking an item while shopping** adds it, with an estimated date. Unticking removes it.
- **"Mark as cooked"** suggests what is finished and what is left. You correct it, and say how many
  portions remain: they become leftovers you can plan.
- What should be eaten soon comes first, with recipes that use it. Past its date, Miam asks
  "still there?" instead of dropping it.
- The shopping list leaves unticked what you already have.

**The dates are cautious estimates for unopened food, not safety advice.** The date on the
packet wins: type it in. They follow [foodsafety.gov](https://www.foodsafety.gov/food-safety-charts/cold-food-storage-charts)
for raw meat and fish and [sante.fr](https://www.sante.fr/petit-guide-de-la-conservation-des-aliments-et-regles-dhygiene)
for leftovers; the others are our own.

## Meal ideas

- **Suggestions** mix home and outside, each with its reasons. The rules are fixed and shown
  on the page: no AI. At home they draw on your recipes and the public ones; outside, on your
  places and those nearby. A place whose hours are unknown is shown as such, and comes later.
- **Filters** by cuisine, ingredient, diet, time, distance or budget. They come before
  everyone's preferences, for that search only. **Allergies always count.**
- **Tastes and allergies** for each member and guest, private to the household.
- **Votes** through a link, without an account. One "no" rules an idea out. Or spin the wheel,
  or play the ideas off two by two.

**Miam never says that a dish is safe.** It says "contains", "to check", or "nothing found in
the written ingredients". It reads recipes, not labels, and knows nothing about traces.

If an access gate (Authelia, oauth2-proxy...) stands in front of Miam, voters without an
account need these paths left open: `/vote`, `/api/vote/open`, `/api/vote/cast`, `/assets/`
and `/icon.svg`. They give the app's public code and, with a valid link, one vote.

## Settings

Each person chooses their theme (light, dark or the phone's), colour, text size, opening page
and language. The choices follow the account on every device.

A household can have an address (Settings, Household): searches start there for all its members.
A phone that shares its position uses that instead. Linked households never see the address.

### What a restaurant's website says

Miam reads up to three pages of the site with plain rules, no AI. A closure found in a sentence is
shown with that sentence and a link, as "announced": it counts as closed only once someone
confirms it. Special days the site publishes as data count directly. Hours from the site are used only when
OpenStreetMap has none. It misses pictures, Facebook pages, sites built entirely in JavaScript
and vague dates ("back in spring").

## Outside services

None needs an account, a key or a subscription, and Miam works without them:

| Service | For | Without it |
|---|---|---|
| public.opendatasoft.com | the weekly list of places in France, from OpenStreetMap | the last list stays; add places by hand |
| data.geopf.fr | addresses in France | type addresses, or tap the map |
| recherche-entreprises.api.gouv.fr | places that closed for good, in France | no alert from the register |
| the restaurants' own websites | closures and hours, for your places every week, for another one when its page is opened (once a day at most) | OpenStreetMap's hours, and the closures you type in |
| fr.wikibooks.org, data.gouv.fr, mangerbouger.fr | public recipes, read once a month | the last ones stay; only your own recipes |
| tile.openstreetmap.org | the map's images | the map has no background |

Each address is a setting (`PLACES_URL`, `GEOCODER_URL`, `BUSINESS_URL`, `TILE_URL`), and an
empty one of the first three turns it off. `RECIPE_SOURCES` does the same for recipes, and `READ_SITES=false` for the restaurants' websites. Nutrition and seasons ship with Miam: see
[their sources and licences](src/data/README.md). "Search the web" on a dish opens DuckDuckGo in
your browser, only when you tap it. Importing a recipe or a link reads that page only.

## Backups

```sh
scripts/backup.sh                                  # writes backups/miam-<date>/
scripts/restore.sh backups/miam-20260101-030000    # here, or on a new machine
```

A backup holds the database and the photos, and is checked for reading. It contains allergies,
addresses and emails in clear: **copy it to another machine, somewhere private**, with your
`.env`. Run it every night from cron, and delete old folders yourself.

A restore goes into a new database that takes the place of the current one only once it is
complete. The previous one stays as `miam_before` until you drop it. Everyone signs in again.
Passwords in `.env` may differ from the ones used when the backup was made.

Without Compose, save the database with `pg_dump --format=custom --no-owner` **and** the
`DATA_DIR` folder. Always restore into an empty database: `pg_restore --clean` over a newer
one leaves tables that stop Miam from starting.

## Security

- Two barriers separate households: the code, and PostgreSQL's row-level security. Tests attack
  every route from another household.
- Passwords are hashed with Argon2, sessions and invitations are stored as hashes, and ten wrong
  passwords block an email for 15 minutes. Vote links are stored as they are, so that the
  household can show them again; they stop working two days after the vote.
- Links to import are fetched only from public addresses, never from your network.
- Someone without an account can only sign in, open an invitation, or answer a vote they have
  the link of, with requests of 20 kB at most.
- The container runs without root, without privileges, on a read-only file system.

What it does not do:

- **Whoever runs the server can read everything.** Miam administrators cannot, in the app.
- Removing someone from your login provider does not end their Miam session, which lasts up to
  30 days: also disable the account in Miam.
- The address of your server and the plain HTTP port are yours to protect: use HTTPS.

To report a flaw, open an issue without the details and ask for a private contact.

## Develop

```sh
make install
make test       # starts a PostgreSQL in Docker
make ui         # build the frontend, then:
make dev-api    # http://localhost:8080
```

`make dev-ui` serves the frontend with live reload. Read [CLAUDE.md](CLAUDE.md) before
changing anything about data access.

## License

[MIT](LICENSE)
