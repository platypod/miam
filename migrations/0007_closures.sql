-- Step 7: places that closed for good, and dishes to cook at home.

-- What the company register says of an establishment. Public facts, common to everyone.
-- Nothing here says who follows it.
CREATE TABLE business (
    siret      text PRIMARY KEY CHECK (siret ~ '^\d{14}$'),
    state      text NOT NULL CHECK (state IN ('open', 'closed', 'unknown')),
    closed_on  date,
    checked_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE business ENABLE ROW LEVEL SECURITY;
CREATE POLICY household_read ON business FOR SELECT USING ((SELECT app_household()) IS NOT NULL);
CREATE POLICY system_all ON business USING ((SELECT app_system()));

-- The number of a place: OpenStreetMap's first, since it follows a change of owner.
CREATE FUNCTION place_siret(ours text, osm text) RETURNS text LANGUAGE sql IMMUTABLE AS
$$ SELECT substring(regexp_replace(coalesce(nullif(osm, ''), ours, ''), '\s', '', 'g') FROM '^\d{14}$') $$;

-- The background check has no household, so PostgreSQL hides every place from it. This gives
-- it the numbers to look up, and nothing about whose they are.
CREATE FUNCTION sirets_to_check() RETURNS SETOF text
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
    SELECT DISTINCT s.siret
    FROM place p LEFT JOIN osm_place o ON o.id = p.osm_id,
         LATERAL (SELECT place_siret(p.siret, o.siret) AS siret) s
    WHERE app_system() AND s.siret IS NOT NULL
      AND NOT EXISTS (SELECT 1 FROM business b WHERE b.siret = s.siret AND b.checked_at > now() - interval '7 days')
    LIMIT 500
$$;

-- The alert people have already answered: the same one is not shown again.
ALTER TABLE place ADD alert_seen text NOT NULL DEFAULT '' CHECK (length(alert_seen) <= 100);

-- "Cook that dish": a dish eaten outside, and our recipe for it.
ALTER TABLE dish
    ADD recipe_id uuid,
    ADD FOREIGN KEY (recipe_id, household_id) REFERENCES recipe (id, household_id) ON DELETE SET NULL (recipe_id);
CREATE INDEX ON dish (recipe_id) WHERE recipe_id IS NOT NULL;
