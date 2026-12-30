-- Accounts, households, invitations, links, sharing.
--
-- Every table has row-level security. The app connects with a role that does
-- not own the tables, so PostgreSQL applies these policies even when a query
-- forgets its WHERE clause. Three transaction-local settings drive them:
--   app.user_id       the signed-in account
--   app.household_id  the household the request works in
--   app.system        'on' only for sign-in and invitations (db.system_tx)
-- Household content (recipe, share_grant) never honours app.system.

CREATE TABLE account (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name          text NOT NULL CHECK (length(name) BETWEEN 1 AND 80),
    email         text,
    password_hash text,
    oidc_issuer   text,
    oidc_subject  text,
    is_admin      boolean NOT NULL DEFAULT false,
    disabled      boolean NOT NULL DEFAULT false,
    language      text NOT NULL DEFAULT 'fr' CHECK (language IN ('fr', 'en')),
    created_at    timestamptz NOT NULL DEFAULT now(),
    UNIQUE (oidc_issuer, oidc_subject),
    CHECK ((password_hash IS NOT NULL) <> (oidc_subject IS NOT NULL))
);
-- Only local accounts sign in by email. A provider account may carry the same
-- address: the two are never linked through it.
CREATE UNIQUE INDEX account_local_email ON account (lower(email)) WHERE password_hash IS NOT NULL;

CREATE TABLE session (
    token_hash bytea PRIMARY KEY,
    account_id uuid NOT NULL REFERENCES account ON DELETE CASCADE,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL
);
CREATE INDEX ON session (account_id);

CREATE TABLE household (
    id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name       text NOT NULL CHECK (length(name) BETWEEN 1 AND 80),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE membership (
    household_id uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    account_id   uuid NOT NULL REFERENCES account ON DELETE CASCADE,
    role         text NOT NULL DEFAULT 'member' CHECK (role IN ('owner', 'member')),
    created_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (household_id, account_id)
);
CREATE INDEX ON membership (account_id);

-- member:  join a household
-- link:    connect two households so they can share items
-- account: open an account without joining anyone (admins, local login only)
CREATE TABLE invitation (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    kind         text NOT NULL CHECK (kind IN ('member', 'link', 'account')),
    household_id uuid REFERENCES household ON DELETE CASCADE,
    token_hash   bytea NOT NULL UNIQUE,
    created_by   uuid REFERENCES account ON DELETE SET NULL,
    created_at   timestamptz NOT NULL DEFAULT now(),
    expires_at   timestamptz NOT NULL,
    used_at      timestamptz,
    CHECK ((household_id IS NULL) = (kind = 'account'))
);
CREATE INDEX ON invitation (household_id);

-- Stored in both directions, so either side is a plain lookup.
CREATE TABLE household_link (
    household_id uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    other_id     uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    created_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (household_id, other_id),
    CHECK (household_id <> other_id)
);
CREATE INDEX ON household_link (other_id);

-- Deliberately minimal: step 2 adds ingredients, steps, tags and import.
CREATE TABLE recipe (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    title        text NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    notes        text NOT NULL DEFAULT '' CHECK (length(notes) <= 20000),
    source_url   text CHECK (source_url ~* '^https?://'),
    created_by   uuid REFERENCES account ON DELETE SET NULL,
    created_at   timestamptz NOT NULL DEFAULT now(),
    updated_at   timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, household_id)
);
CREATE INDEX ON recipe (household_id);

-- One nullable column per shareable type (place comes in step 3). The composite
-- keys guarantee that the item belongs to the sharing household and that both
-- households are linked: removing the link removes every share.
CREATE TABLE share_grant (
    id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    from_household_id uuid NOT NULL,
    to_household_id   uuid NOT NULL,
    recipe_id         uuid,
    created_by        uuid REFERENCES account ON DELETE SET NULL,
    created_at        timestamptz NOT NULL DEFAULT now(),
    CHECK (num_nonnulls(recipe_id) = 1),
    UNIQUE (recipe_id, to_household_id),
    FOREIGN KEY (from_household_id, to_household_id)
        REFERENCES household_link (household_id, other_id) ON DELETE CASCADE,
    FOREIGN KEY (recipe_id, from_household_id)
        REFERENCES recipe (id, household_id) ON DELETE CASCADE
);
CREATE INDEX ON share_grant (to_household_id);

-- ---------------------------------------------------------------- context

CREATE FUNCTION app_user_id() RETURNS uuid LANGUAGE sql STABLE
    AS $$ SELECT nullif(current_setting('app.user_id', true), '')::uuid $$;

CREATE FUNCTION app_system() RETURNS boolean LANGUAGE sql STABLE
    AS $$ SELECT coalesce(current_setting('app.system', true), '') = 'on' $$;

-- The active household, only if the account really is a member. SECURITY DEFINER
-- so that policies on membership can use it without recursing into themselves.
CREATE FUNCTION app_household() RETURNS uuid LANGUAGE sql STABLE SECURITY DEFINER
    SET search_path = public, pg_temp
    AS $$
        SELECT m.household_id FROM membership m
        WHERE m.account_id = app_user_id()
          AND m.household_id = nullif(current_setting('app.household_id', true), '')::uuid
    $$;

-- --------------------------------------------------------------- policies

ALTER TABLE account        ENABLE ROW LEVEL SECURITY;
ALTER TABLE session        ENABLE ROW LEVEL SECURITY;
ALTER TABLE household      ENABLE ROW LEVEL SECURITY;
ALTER TABLE membership     ENABLE ROW LEVEL SECURITY;
ALTER TABLE invitation     ENABLE ROW LEVEL SECURITY;
ALTER TABLE household_link ENABLE ROW LEVEL SECURITY;
ALTER TABLE recipe         ENABLE ROW LEVEL SECURITY;
ALTER TABLE share_grant    ENABLE ROW LEVEL SECURITY;

CREATE POLICY system_all ON session USING ((SELECT app_system()));

CREATE POLICY system_all ON account USING ((SELECT app_system()));
CREATE POLICY self_read ON account FOR SELECT USING (id = (SELECT app_user_id()));
CREATE POLICY self_update ON account FOR UPDATE USING (id = (SELECT app_user_id()));
CREATE POLICY comember_read ON account FOR SELECT USING (
    id IN (SELECT account_id FROM membership WHERE household_id = (SELECT app_household())));

CREATE POLICY system_all ON membership USING ((SELECT app_system()));
CREATE POLICY self_read ON membership FOR SELECT USING (account_id = (SELECT app_user_id()));
CREATE POLICY household_read ON membership FOR SELECT USING (household_id = (SELECT app_household()));
CREATE POLICY household_update ON membership FOR UPDATE USING (household_id = (SELECT app_household()));
CREATE POLICY household_delete ON membership FOR DELETE USING (household_id = (SELECT app_household()));

CREATE POLICY system_all ON household USING ((SELECT app_system()));
CREATE POLICY member_read ON household FOR SELECT USING (
    id IN (SELECT household_id FROM membership WHERE account_id = (SELECT app_user_id())));
CREATE POLICY linked_read ON household FOR SELECT USING (
    id IN (SELECT other_id FROM household_link WHERE household_id = (SELECT app_household())));
CREATE POLICY own_update ON household FOR UPDATE USING (id = (SELECT app_household()));
CREATE POLICY own_delete ON household FOR DELETE USING (id = (SELECT app_household()));

CREATE POLICY system_all ON invitation USING ((SELECT app_system()));
CREATE POLICY own_all ON invitation USING (household_id = (SELECT app_household()));

CREATE POLICY system_all ON household_link USING ((SELECT app_system()));
CREATE POLICY own_read ON household_link FOR SELECT
    USING ((SELECT app_household()) IN (household_id, other_id));
CREATE POLICY own_delete ON household_link FOR DELETE
    USING ((SELECT app_household()) IN (household_id, other_id));

CREATE POLICY either_read ON share_grant FOR SELECT
    USING ((SELECT app_household()) IN (from_household_id, to_household_id));
CREATE POLICY sharer_insert ON share_grant FOR INSERT
    WITH CHECK (from_household_id = (SELECT app_household()));
-- The receiving side may also drop a share it no longer wants.
CREATE POLICY either_delete ON share_grant FOR DELETE
    USING ((SELECT app_household()) IN (from_household_id, to_household_id));

CREATE POLICY own_all ON recipe USING (household_id = (SELECT app_household()));
CREATE POLICY shared_read ON recipe FOR SELECT USING (
    id IN (SELECT recipe_id FROM share_grant WHERE to_household_id = (SELECT app_household())));
