-- Step 6: who eats what, and votes open to people without an account.

-- A member's profile has the account's id. A guest has no account, only a profile.
-- Health information: never shared, never shown to a voter.
CREATE TABLE person (
    household_id   uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    id             uuid NOT NULL DEFAULT gen_random_uuid(),
    account_id     uuid,
    name           text NOT NULL DEFAULT '' CHECK (length(name) <= 80),  -- a guest's
    allergens      text[] NOT NULL DEFAULT '{}',  -- codes of src/data/contents.csv
    allergy_foods  text[] NOT NULL DEFAULT '{}',  -- foods, for what the 14 allergens leave out
    diets          text[] NOT NULL DEFAULT '{}',
    dislikes       text[] NOT NULL DEFAULT '{}',
    likes          text[] NOT NULL DEFAULT '{}',
    cuisines       text[] NOT NULL DEFAULT '{}',
    created_at     timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (household_id, id),
    CHECK (account_id = id OR (account_id IS NULL AND name <> '')),
    -- Someone who leaves the household takes their profile away.
    FOREIGN KEY (household_id, account_id) REFERENCES membership ON DELETE CASCADE
);

CREATE TABLE vote (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    title        text NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    -- In clear, unlike other tokens: every member must be able to send the link again, and
    -- it opens this one vote only.
    token        text NOT NULL UNIQUE,
    day          date NOT NULL,
    meal         text NOT NULL CHECK (meal IN ('lunch', 'dinner')),
    created_by   uuid REFERENCES account ON DELETE SET NULL,
    created_at   timestamptz NOT NULL DEFAULT now(),
    closes_at    timestamptz NOT NULL,
    -- The result stays readable a little longer. Then the link opens nothing.
    expires_at   timestamptz NOT NULL,
    UNIQUE (id, household_id)
);
CREATE INDEX ON vote (household_id, created_at);

CREATE TABLE vote_option (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id uuid NOT NULL,
    vote_id      uuid NOT NULL,
    position     integer NOT NULL,
    kind         text NOT NULL CHECK (kind IN ('recipe', 'leftover', 'place', 'text')),
    title        text NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    -- To put the winner on the plan. Voters only ever get the title.
    recipe_id    uuid REFERENCES recipe ON DELETE SET NULL,
    place_id     uuid REFERENCES place ON DELETE SET NULL,
    stock_id     uuid,
    FOREIGN KEY (vote_id, household_id) REFERENCES vote (id, household_id) ON DELETE CASCADE,
    FOREIGN KEY (household_id, stock_id) REFERENCES stock_item ON DELETE SET NULL (stock_id)
);
CREATE INDEX ON vote_option (vote_id, position);
CREATE INDEX ON vote_option (recipe_id);
CREATE INDEX ON vote_option (place_id);
CREATE INDEX ON vote_option (household_id, stock_id);

CREATE TABLE ballot (
    vote_id      uuid NOT NULL,
    household_id uuid NOT NULL,
    voter        bytea NOT NULL,  -- hash of a secret kept by the voter's browser, to change their mind
    name         text NOT NULL CHECK (length(name) BETWEEN 1 AND 40),
    marks        jsonb NOT NULL,  -- option id: yes | ok | no
    created_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (vote_id, voter),
    FOREIGN KEY (vote_id, household_id) REFERENCES vote (id, household_id) ON DELETE CASCADE
);

-- The vote opened by the link in hand, and nothing else. SECURITY DEFINER for the same
-- reason as app_household().
CREATE FUNCTION app_vote() RETURNS uuid LANGUAGE sql STABLE SECURITY DEFINER
    SET search_path = public, pg_temp
    AS $$
        SELECT id FROM vote
        WHERE token = nullif(current_setting('app.vote', true), '') AND expires_at > now()
    $$;

ALTER TABLE person      ENABLE ROW LEVEL SECURITY;
ALTER TABLE vote        ENABLE ROW LEVEL SECURITY;
ALTER TABLE vote_option ENABLE ROW LEVEL SECURITY;
ALTER TABLE ballot      ENABLE ROW LEVEL SECURITY;

CREATE POLICY own_all ON person      USING (household_id = (SELECT app_household()));
CREATE POLICY own_all ON vote        USING (household_id = (SELECT app_household()));
CREATE POLICY own_all ON vote_option USING (household_id = (SELECT app_household()));
CREATE POLICY own_all ON ballot      USING (household_id = (SELECT app_household()));

CREATE POLICY link_read   ON vote        FOR SELECT USING (id = (SELECT app_vote()));
CREATE POLICY link_read   ON vote_option FOR SELECT USING (vote_id = (SELECT app_vote()));
CREATE POLICY link_read   ON ballot      FOR SELECT USING (vote_id = (SELECT app_vote()));
CREATE POLICY link_insert ON ballot      FOR INSERT WITH CHECK (vote_id = (SELECT app_vote()));
CREATE POLICY link_update ON ballot      FOR UPDATE USING (vote_id = (SELECT app_vote()));
