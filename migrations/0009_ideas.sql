-- Recipes published by others under terms that allow this, read by src/public_recipes.py.
-- Common to everyone, like osm_place. Nothing points to it: a household keeps its own copy.
CREATE TABLE public_recipe (
    id           uuid PRIMARY KEY,   -- made from `source` and `ref`: the same after every refresh
    source       text NOT NULL,
    ref          text NOT NULL,      -- its name or number there
    title        text NOT NULL,
    search       text NOT NULL,      -- title, tags and foods in comparable form
    url          text NOT NULL,
    servings     integer,
    prep_minutes integer,
    cook_minutes integer,
    meal         boolean NOT NULL,   -- a dish for lunch or dinner, not a cake or a sauce
    tags         text[] NOT NULL,
    lines        text[] NOT NULL,    -- ingredients as written
    steps        text[] NOT NULL,    -- empty: read on the site when someone wants the recipe
    foods        text[] NOT NULL,    -- those we recognise in `lines`
    read_at      timestamptz NOT NULL DEFAULT now(),
    UNIQUE (source, ref)
);
ALTER TABLE public_recipe ENABLE ROW LEVEL SECURITY;
CREATE POLICY everyone_read ON public_recipe FOR SELECT USING (true);
CREATE POLICY system_all ON public_recipe USING ((SELECT app_system())) WITH CHECK ((SELECT app_system()));

-- What a household usually buys, to suggest it again.
CREATE TABLE usual_item (
    household_id uuid NOT NULL REFERENCES household ON DELETE CASCADE,
    key          text NOT NULL CHECK (length(key) BETWEEN 1 AND 500),  -- the food, without its amount
    name         text NOT NULL DEFAULT '' CHECK (length(name) <= 500), -- as last written; empty: the food's name
    food         text,
    times        integer NOT NULL DEFAULT 1,
    last_at      timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (household_id, key),
    CHECK (name <> '' OR food IS NOT NULL)
);
ALTER TABLE usual_item ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_all ON usual_item USING (household_id = (SELECT app_household()));

-- Meal ideas now open first. "week" was the default, so it was nobody's choice.
ALTER TABLE account ALTER start_page SET DEFAULT 'tonight';
UPDATE account SET start_page = 'tonight' WHERE start_page = 'week';
