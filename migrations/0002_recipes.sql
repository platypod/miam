-- Step 2: servings, times, tags, steps, and ingredient lines the app has read.

ALTER TABLE recipe
    ADD servings     integer CHECK (servings BETWEEN 1 AND 1000),
    ADD prep_minutes integer CHECK (prep_minutes BETWEEN 0 AND 100000),
    ADD cook_minutes integer CHECK (cook_minutes BETWEEN 0 AND 100000),
    ADD tags         text[] NOT NULL DEFAULT '{}',
    ADD steps        text[] NOT NULL DEFAULT '{}';

-- `raw` is what the person wrote and what they see. The rest is our reading of it
-- (src/ingredients.py), corrected by them when status is 'checked'.
CREATE TABLE ingredient (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id uuid NOT NULL,
    recipe_id    uuid NOT NULL,
    position     integer NOT NULL,
    raw          text NOT NULL CHECK (length(raw) BETWEEN 1 AND 500),
    status       text NOT NULL CHECK (status IN ('read', 'unread', 'checked', 'heading')),
    quantity     double precision CHECK (quantity > 0),
    quantity_max double precision CHECK (quantity_max > 0),
    unit         text,
    food         text,  -- an id of src/data/foods.csv
    -- Where the quantity stands in `raw`, to scale the recipe.
    qty_start    integer,
    qty_end      integer,
    FOREIGN KEY (recipe_id, household_id) REFERENCES recipe (id, household_id) ON DELETE CASCADE
);
CREATE INDEX ON ingredient (recipe_id, position);
CREATE INDEX ON ingredient (household_id, food);

-- What a household taught the app: these words mean this food.
CREATE TABLE food_correction (
    household_id uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    phrase       text NOT NULL CHECK (length(phrase) BETWEEN 1 AND 500),
    food         text NOT NULL,
    PRIMARY KEY (household_id, phrase)
);

ALTER TABLE ingredient      ENABLE ROW LEVEL SECURITY;
ALTER TABLE food_correction ENABLE ROW LEVEL SECURITY;

CREATE POLICY own_all ON ingredient USING (household_id = (SELECT app_household()));
CREATE POLICY shared_read ON ingredient FOR SELECT USING (
    recipe_id IN (SELECT recipe_id FROM share_grant WHERE to_household_id = (SELECT app_household())));
CREATE POLICY own_all ON food_correction USING (household_id = (SELECT app_household()));
