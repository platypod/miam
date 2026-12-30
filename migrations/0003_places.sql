-- Step 3: places, visits, dishes, photos, and a copy of OpenStreetMap's food places.

-- Reference data, common to everyone. Replaced as a whole by src/osm.py, so nothing
-- points to it with a foreign key: a household's own data survives every refresh.
CREATE TABLE osm_place (
    id            text PRIMARY KEY,  -- 'node/123', as in openstreetmap.org addresses
    name          text NOT NULL,
    search        text NOT NULL,     -- the name in comparable form (text.plain)
    kind          text NOT NULL,
    lat           double precision NOT NULL,
    lon           double precision NOT NULL,
    city          text NOT NULL DEFAULT '',
    cuisine       text[] NOT NULL DEFAULT '{}',
    vegetarian    boolean,           -- null: not known
    vegan         boolean,
    takeaway      boolean,
    opening_hours text NOT NULL DEFAULT '',
    phone         text NOT NULL DEFAULT '',
    website       text NOT NULL DEFAULT '',
    siret         text NOT NULL DEFAULT ''
);
CREATE INDEX ON osm_place (lat, lon);
CREATE INDEX ON osm_place (search);

CREATE TABLE reference_state (
    name         text PRIMARY KEY,
    refreshed_at timestamptz NOT NULL,
    rows         integer NOT NULL
);

-- The files are in DATA_DIR/photos/<household>/<id>.jpg (src/photos.py).
CREATE TABLE photo (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    created_at   timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, household_id)
);
CREATE INDEX ON photo (household_id);

ALTER TABLE recipe
    ADD photo_id uuid,
    ADD FOREIGN KEY (photo_id, household_id) REFERENCES photo (id, household_id) ON DELETE SET NULL (photo_id);

CREATE TABLE place (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id  uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    osm_id        text,
    name          text NOT NULL CHECK (length(name) BETWEEN 1 AND 200),
    -- Null when an import gave no position: the place waits to be located.
    lat           double precision CHECK (lat BETWEEN -90 AND 90),
    lon           double precision CHECK (lon BETWEEN -180 AND 180),
    address       text NOT NULL DEFAULT '' CHECK (length(address) <= 500),
    cuisine       text[] NOT NULL DEFAULT '{}',
    phone         text NOT NULL DEFAULT '' CHECK (length(phone) <= 100),
    website       text CHECK (website ~* '^https?://' AND length(website) <= 2000),
    source_url    text CHECK (source_url ~* '^https?://' AND length(source_url) <= 2000),
    opening_hours text NOT NULL DEFAULT '' CHECK (length(opening_hours) <= 1000),
    siret         text NOT NULL DEFAULT '' CHECK (length(siret) <= 20),
    status        text NOT NULL DEFAULT 'to_try' CHECK (status IN ('to_try', 'visited')),
    favourite     boolean NOT NULL DEFAULT false,
    rating        double precision CHECK (rating BETWEEN 0.5 AND 5),
    notes         text NOT NULL DEFAULT '' CHECK (length(notes) <= 20000),
    tags          text[] NOT NULL DEFAULT '{}',
    created_by    uuid REFERENCES account ON DELETE SET NULL,
    created_at    timestamptz NOT NULL DEFAULT now(),
    updated_at    timestamptz NOT NULL DEFAULT now(),
    CHECK ((lat IS NULL) = (lon IS NULL)),
    UNIQUE (id, household_id),
    UNIQUE (household_id, osm_id)
);

CREATE TABLE visit (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id uuid NOT NULL,
    place_id     uuid NOT NULL,
    visited_on   date NOT NULL,
    people       text[] NOT NULL DEFAULT '{}',
    total        numeric(10, 2) CHECK (total >= 0),
    notes        text NOT NULL DEFAULT '' CHECK (length(notes) <= 5000),
    UNIQUE (id, household_id),
    FOREIGN KEY (place_id, household_id) REFERENCES place (id, household_id) ON DELETE CASCADE
);
CREATE INDEX ON visit (place_id, visited_on);

CREATE TABLE dish (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id uuid NOT NULL,
    visit_id     uuid NOT NULL,
    position     integer NOT NULL,
    name         text NOT NULL CHECK (length(name) BETWEEN 1 AND 200),
    rating       double precision CHECK (rating BETWEEN 0.5 AND 5),
    price        numeric(10, 2) CHECK (price >= 0),
    photo_id     uuid,
    FOREIGN KEY (visit_id, household_id) REFERENCES visit (id, household_id) ON DELETE CASCADE,
    FOREIGN KEY (photo_id, household_id) REFERENCES photo (id, household_id) ON DELETE SET NULL (photo_id)
);
CREATE INDEX ON dish (visit_id, position);

ALTER TABLE share_grant
    DROP CONSTRAINT share_grant_recipe_id_check,
    ADD place_id uuid,
    ADD CHECK (num_nonnulls(recipe_id, place_id) = 1),
    ADD UNIQUE (place_id, to_household_id),
    ADD FOREIGN KEY (place_id, from_household_id) REFERENCES place (id, household_id) ON DELETE CASCADE;

ALTER TABLE osm_place       ENABLE ROW LEVEL SECURITY;
ALTER TABLE reference_state ENABLE ROW LEVEL SECURITY;
ALTER TABLE photo           ENABLE ROW LEVEL SECURITY;
ALTER TABLE place           ENABLE ROW LEVEL SECURITY;
ALTER TABLE visit           ENABLE ROW LEVEL SECURITY;
ALTER TABLE dish            ENABLE ROW LEVEL SECURITY;

CREATE POLICY everyone_read ON osm_place FOR SELECT USING (true);
CREATE POLICY system_all ON osm_place USING ((SELECT app_system()));
CREATE POLICY everyone_read ON reference_state FOR SELECT USING (true);
CREATE POLICY system_all ON reference_state USING ((SELECT app_system()));

CREATE POLICY own_all ON place USING (household_id = (SELECT app_household()));
CREATE POLICY shared_read ON place FOR SELECT USING (
    id IN (SELECT place_id FROM share_grant WHERE to_household_id = (SELECT app_household())));
-- Visits say who was where and when: never shared, even when the place is.
CREATE POLICY own_all ON visit USING (household_id = (SELECT app_household()));
CREATE POLICY own_all ON dish USING (household_id = (SELECT app_household()));

CREATE POLICY own_all ON photo USING (household_id = (SELECT app_household()));
-- Only the photo of a recipe shared with us (recipe's own policies decide which).
CREATE POLICY shared_read ON photo FOR SELECT USING (id IN (SELECT photo_id FROM recipe));
