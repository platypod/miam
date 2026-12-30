-- Step 4: the week's plan and the shopping list. Neither can ever be shared.

-- Ids come from the phones, which create things while offline. They are therefore only
-- unique inside a household: a clash must not reveal what another household holds.
CREATE TABLE plan_entry (
    household_id uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    id           uuid NOT NULL,
    day          date NOT NULL,
    meal         text NOT NULL CHECK (meal IN ('lunch', 'dinner')),
    kind         text NOT NULL CHECK (kind IN ('recipe', 'leftover', 'place', 'text')),
    -- May be another household's, shared with us. The title stays if it goes away.
    recipe_id    uuid REFERENCES recipe ON DELETE SET NULL,
    place_id     uuid REFERENCES place ON DELETE SET NULL,
    title        text NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    servings     integer CHECK (servings BETWEEN 1 AND 1000),
    listed       boolean NOT NULL DEFAULT false,  -- its ingredients went to the shopping list
    created_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (household_id, id)
);
CREATE INDEX ON plan_entry (household_id, day);
CREATE INDEX ON plan_entry (recipe_id);
CREATE INDEX ON plan_entry (place_id);

CREATE TABLE shopping_item (
    household_id uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    id           uuid NOT NULL,
    -- Empty: shown as the food's name, in the reader's language.
    name         text NOT NULL DEFAULT '' CHECK (length(name) <= 500),
    food         text,
    aisle        text NOT NULL DEFAULT 'other',
    done         boolean NOT NULL DEFAULT false,
    -- Written or reworded by a person: stays when the meals that needed it go away.
    manual       boolean NOT NULL,
    created_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (household_id, id),
    CHECK (name <> '' OR food IS NOT NULL)
);

-- How much of an item each planned meal needs.
CREATE TABLE shopping_need (
    household_id uuid NOT NULL,
    item_id      uuid NOT NULL,
    entry_id     uuid NOT NULL,
    quantity     double precision CHECK (quantity > 0),
    unit         text,  -- 'x': times a line we could not read, kept as written
    FOREIGN KEY (household_id, item_id) REFERENCES shopping_item ON DELETE CASCADE,
    FOREIGN KEY (household_id, entry_id) REFERENCES plan_entry ON DELETE CASCADE
);
CREATE INDEX ON shopping_need (household_id, item_id);
CREATE INDEX ON shopping_need (household_id, entry_id);

-- Changes already received, so that a phone can safely send one twice.
CREATE TABLE applied_change (
    household_id uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    id           uuid NOT NULL,
    applied_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (household_id, id)
);

ALTER TABLE plan_entry     ENABLE ROW LEVEL SECURITY;
ALTER TABLE shopping_item  ENABLE ROW LEVEL SECURITY;
ALTER TABLE shopping_need  ENABLE ROW LEVEL SECURITY;
ALTER TABLE applied_change ENABLE ROW LEVEL SECURITY;

CREATE POLICY own_all ON plan_entry     USING (household_id = (SELECT app_household()));
CREATE POLICY own_all ON shopping_item  USING (household_id = (SELECT app_household()));
CREATE POLICY own_all ON shopping_need  USING (household_id = (SELECT app_household()));
CREATE POLICY own_all ON applied_change USING (household_id = (SELECT app_household()));
