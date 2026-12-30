-- Step 5: what is at home, roughly, and what was cooked. Never shared.

CREATE TABLE stock_item (
    household_id uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    -- A ticked shopping item gives its id to what it becomes, so that unticking finds it.
    id           uuid NOT NULL,
    name         text NOT NULL DEFAULT '' CHECK (length(name) <= 500),
    food         text,
    place        text NOT NULL CHECK (place IN ('fridge', 'freezer', 'pantry')),
    -- Null: there is some. Most things are never counted.
    quantity     double precision CHECK (quantity > 0),
    unit         text,
    expires_on   date,
    -- True: our guess (src/data/keeping.csv). False: a person read it on the packet.
    estimated    boolean NOT NULL DEFAULT true,
    thawed       boolean NOT NULL DEFAULT false,  -- must not be frozen again
    leftover     boolean NOT NULL DEFAULT false,
    recipe_id    uuid REFERENCES recipe ON DELETE SET NULL,
    portions     integer CHECK (portions BETWEEN 1 AND 1000),
    created_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (household_id, id),
    CHECK (name <> '' OR food IS NOT NULL)
);
CREATE INDEX ON stock_item (recipe_id);

ALTER TABLE plan_entry
    ADD cooked boolean NOT NULL DEFAULT false,  -- cooked, or eaten for leftovers
    ADD stock_id uuid,                          -- the leftovers this meal will finish
    ADD FOREIGN KEY (household_id, stock_id) REFERENCES stock_item ON DELETE SET NULL (stock_id);
CREATE INDEX ON plan_entry (household_id, stock_id);

ALTER TABLE stock_item ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_all ON stock_item USING (household_id = (SELECT app_household()));
