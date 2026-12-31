-- What restaurants say on their own website: public facts, common to everyone. Nothing here
-- says who follows a site.
CREATE TABLE site (
    url        text PRIMARY KEY CHECK (length(url) <= 2000),
    hours      text NOT NULL DEFAULT '',  -- usual hours, the OpenStreetMap way
    special    text NOT NULL DEFAULT '',  -- days open at other hours, the same way
    read_at    timestamptz,               -- the last time it answered
    checked_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE site_notice (
    id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    url       text NOT NULL REFERENCES site ON DELETE CASCADE,
    first_day date NOT NULL,
    last_day  date NOT NULL CHECK (last_day >= first_day),
    quote     text NOT NULL CHECK (length(quote) <= 400),
    sure      boolean NOT NULL,           -- given as data: counts as closed. Otherwise, to be confirmed
    dismissed boolean NOT NULL DEFAULT false,
    UNIQUE (url, first_day, last_day)
);
ALTER TABLE site ENABLE ROW LEVEL SECURITY;
ALTER TABLE site_notice ENABLE ROW LEVEL SECURITY;
CREATE POLICY household_read ON site FOR SELECT USING ((SELECT app_household()) IS NOT NULL);
CREATE POLICY system_all ON site USING ((SELECT app_system()));
CREATE POLICY household_read ON site_notice FOR SELECT USING ((SELECT app_household()) IS NOT NULL);
CREATE POLICY system_all ON site_notice USING ((SELECT app_system()));

-- The website of a saved place: ours, else OpenStreetMap's.
CREATE FUNCTION place_site(ours text, osm text) RETURNS text LANGUAGE sql STABLE AS
$$ SELECT coalesce(nullif(ours, ''), (SELECT nullif(o.website, '') FROM osm_place o WHERE o.id = osm)) $$;
CREATE INDEX ON osm_place USING hash (website);

-- "That is not a closure": said by a household that has the place.
CREATE POLICY place_dismiss ON site_notice FOR UPDATE
    USING (url IN (SELECT place_site(p.website, p.osm_id) FROM place p))
    WITH CHECK (dismissed);

-- As for the company register: the addresses to read, and nothing about whose they are. An
-- address given for several places is a chain's: its hours are not those of one restaurant.
CREATE FUNCTION sites_to_check() RETURNS SETOF text
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
    SELECT u.url FROM (SELECT DISTINCT place_site(p.website, p.osm_id) AS url FROM place p) u
    WHERE app_system() AND u.url IS NOT NULL AND length(u.url) <= 2000
      AND NOT EXISTS (SELECT 1 FROM site s WHERE s.url = u.url AND s.checked_at > now() - interval '7 days')
      AND (SELECT count(*) FROM osm_place o WHERE o.website = u.url) <= 1
    LIMIT 300
$$;

-- Where a household lives, to search around it. Apart from `household`, which linked
-- households can read.
CREATE TABLE household_home (
    household_id uuid PRIMARY KEY REFERENCES household ON DELETE CASCADE,
    lat          double precision NOT NULL CHECK (lat BETWEEN -90 AND 90),
    lon          double precision NOT NULL CHECK (lon BETWEEN -180 AND 180),
    label        text NOT NULL CHECK (length(label) BETWEEN 1 AND 200)
);
ALTER TABLE household_home ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_all ON household_home USING (household_id = (SELECT app_household()));
CREATE POLICY member_read ON household_home FOR SELECT USING (
    household_id IN (SELECT household_id FROM membership WHERE account_id = (SELECT app_user_id())));
