-- Days when a place is closed, typed in by people: holidays, works, a private event.
-- On a place known to OpenStreetMap they belong to the public place, and every household sees
-- them. Nothing says who wrote them. A place typed by hand has no public identity: only those
-- who see it see its closed days.
CREATE TABLE closed_days (
    id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    osm_id    text,
    place_id  uuid REFERENCES place ON DELETE CASCADE,
    first_day date NOT NULL,
    last_day  date NOT NULL CHECK (last_day BETWEEN first_day AND first_day + 366),
    CHECK (num_nonnulls(osm_id, place_id) = 1),
    UNIQUE NULLS NOT DISTINCT (osm_id, place_id, first_day, last_day)
);
CREATE INDEX ON closed_days (place_id) WHERE place_id IS NOT NULL;
ALTER TABLE closed_days ENABLE ROW LEVEL SECURITY;
CREATE POLICY everyone_read ON closed_days FOR SELECT USING (
    osm_id IS NOT NULL AND (SELECT app_household()) IS NOT NULL);
-- Written, and corrected, by any household that has the place. `place` applies its own policies.
CREATE POLICY place_all ON closed_days USING (
    osm_id IN (SELECT p.osm_id FROM place p) OR place_id IN (SELECT p.id FROM place p));

-- How the app looks for a person, on all their devices.
ALTER TABLE account
    ADD theme      text NOT NULL DEFAULT 'auto'   CHECK (theme IN ('auto', 'light', 'dark')),
    ADD palette    text NOT NULL DEFAULT 'orange' CHECK (palette IN ('orange', 'green', 'blue', 'purple', 'grey')),
    ADD text_size  text NOT NULL DEFAULT 'normal' CHECK (text_size IN ('normal', 'large', 'larger')),
    ADD start_page text NOT NULL DEFAULT 'week'   CHECK (start_page IN ('week', 'tonight', 'shopping', 'recipes', 'places'));
