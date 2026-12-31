-- A score and a note, on a place or on one of its dishes, without writing a whole visit.
ALTER TABLE dish
    ALTER visit_id DROP NOT NULL,
    ADD place_id uuid,
    ADD notes text NOT NULL DEFAULT '' CHECK (length(notes) <= 2000),
    ADD CHECK (num_nonnulls(visit_id, place_id) = 1),
    ADD FOREIGN KEY (place_id, household_id) REFERENCES place (id, household_id) ON DELETE CASCADE;
CREATE INDEX ON dish (place_id);
