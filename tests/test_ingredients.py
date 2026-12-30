"""Reading ingredient lines. `ingredient_lines.csv` holds real lines, checked by hand.

How well the reader did on lines it had never seen, counting a line as right only when
quantity, unit and food all are, and a flagged line as wrong:
  first run, 300 lines:            268 right (89 %), 19 flagged, 13 silently wrong
  after fixing those, 102 others:   94 right (92 %),  3 flagged,  5 silently wrong
All are fixed since, so passing this file says nothing about new lines: to measure
again, collect new ones.
"""

import csv
import re
from pathlib import Path

import pytest

from ingredients import UNITS, foods, phrase_key, read, split

with (Path(__file__).parent / "data" / "ingredient_lines.csv").open(encoding="utf-8") as file:
    REFERENCE = list(csv.DictReader(file, delimiter=";"))


def test_reference_lines():
    wrong = []
    for r in REFERENCE:
        line = read(r["line"])
        got = (line.status, "" if line.quantity is None else f"{line.quantity:g}", line.unit or "", line.food or "")
        if got != (r["status"], r["quantity"], r["unit"], r["food"]):
            wrong.append((r["line"], got))
    assert not wrong


@pytest.mark.parametrize("raw, quantity, unit, food", [
    ("2 cuillères à soupe d'huile d'olive", 2, "tbsp", "huile-d-olive"),
    ("1 1/2 cups milk", 1.5, "cup", "lait"),
    ("½ citron", 0.5, None, "citron"),
    ("le jus d'un demi citron", 0.5, None, "citron"),
    ("1 citron et demi", 1.5, None, "citron"),
    ("1 000 g de pommes de terre", 1000, "g", "pomme-de-terre"),
    ("Farine : 200 g", 200, "g", "farine"),
    ("2 boîtes de 400 g de tomates pelées", 2, "can", "tomate-en-conserve"),
    ("2 noix de beurre", 2, "knob", "beurre"),
    ("6 noix de Saint-Jacques", 6, None, "saint-jacques"),
    ("1 (14 oz) can chopped tomatoes", 1, "can", "tomate-en-conserve"),
])
def test_quantities(raw, quantity, unit, food):
    line = read(raw)
    assert (line.status, line.quantity, line.unit, line.food) == ("read", quantity, unit, food)


@pytest.mark.parametrize("raw", [
    "500 g de licorne", "12 to mates cerise", "200 g de lardons végans", "250 g de pâte à choux", "",
    "prendre un bon jus",
])
def test_asks_rather_than_guesses(raw):
    assert read(raw).status == "unread"


def test_meat_free_is_not_meat():
    assert read("1 steak végétal").food == "steak-vegetal"


def test_several_ingredients_on_one_line():
    assert split("Sel, poivre et huile d'olive") == ["Sel", "Poivre", "Huile d'olive"]
    assert split("180 g de sucre + 300 g d'eau") == ["180 g de sucre", "300 g d'eau"]
    assert split("2 oeufs, battus") == ["2 oeufs, battus"]
    assert split("Fromage blanc, bien égoutté") == ["Fromage blanc, bien égoutté"]


def test_quantity_position_allows_scaling():
    line = read("Un ½ chou-fleur")
    assert line.raw[line.start:line.end] == "½"
    line = read("150 à 200 g de linguines")
    assert (line.raw[line.start:line.end], line.quantity_max) == ("150 à 200", 200)


def test_corrections_win():
    assert read("3 patidoux", {phrase_key("Patidoux"): "potiron"}).food == "potiron"


def test_food_list():
    assert len(foods()) > 350
    assert all(f.fr and f.en and f.aisle for f in foods().values())


def test_long_nonsense_is_fast():
    for text in ("1" * 500, "a " * 250, "1 " * 250, "(" * 500, "d'" * 250, "1/" * 250):
        read(text), split(text)


def test_every_unit_has_a_name_on_screen():
    texts = (Path(__file__).parent.parent / "frontend/src/i18n.ts").read_text(encoding="utf-8")
    named = re.findall(r"units: \{([^}]*)\}", texts)
    assert len(named) == 2
    for names in named:
        assert set(re.findall(r"(\w+): '", names)) == UNITS
