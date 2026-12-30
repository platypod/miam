# Miam

What to eat, at home or outside, for several households. Self-hosted, phone first,
in French and English.

**Status: early development.** Households, sharing and recipes work.
Eating out, the week's plan and the shopping list come next. The full plan is in
[the design](https://github.com/platypod/platypod/blob/main/docs/plans/food-app.md).

## Run it

You need Docker.

```sh
cp .env.example .env    # then fill in the three secrets
docker compose up -d
docker compose logs app | grep "setup code"
```

Open <http://localhost:8080> and create the first administrator with that code.

To sign in through a provider such as Authelia instead, fill in the `OIDC_` settings
in `.env`. Local accounts are then turned off, and people who already had one start
again with a new account: the two are never linked by email.

**Already have a PostgreSQL?** Create a database and two roles: one that owns the
database, one that owns nothing. Set `DATABASE_OWNER_URL` and `DATABASE_URL` to them.
Miam refuses to start if the second one could bypass household separation.

## How households work

- Everything belongs to one household. A person can be in several.
- **Invite a member**: they see everything in the household.
- **Link another household**: nothing is visible until you share a recipe with it.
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
