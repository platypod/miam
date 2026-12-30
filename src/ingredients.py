"""Reads one ingredient line: quantity, unit and food. French first, English too.

Rules only. What the rules do not fully understand is marked "unread" and shown to
the user as written, because shopping, stock and allergies build on the result:
better no answer than a wrong one.
"""

import csv
import re
import unicodedata
from dataclasses import dataclass
from functools import cache
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


@dataclass(frozen=True)
class Food:
    id: str
    fr: str
    en: str
    aisle: str


@dataclass
class Line:
    raw: str
    status: str = "unread"  # read | unread | heading
    quantity: float | None = None
    quantity_max: float | None = None  # "2 à 3"
    unit: str | None = None
    food: str | None = None
    # The words naming the food, as written: what a correction is remembered for.
    phrase: str = ""
    # Where the quantity stands in `raw`, to scale a recipe without rewriting the line.
    start: int | None = None
    end: int | None = None


# ------------------------------------------------------------------- words


def _plain(text: str) -> str:
    text = text.lower().replace("œ", "oe").replace("æ", "ae").replace("’", "'")
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


_STOP = set("de du des d l la le les a au aux of the en et".split())


def _words(text: str) -> list[str]:
    """Comparable words: no accents, no plural, no small words."""
    words = [w for w in re.split(r"[^a-z0-9]+", _plain(text)) if w and w not in _STOP]
    return [w[:-1] if len(w) > 3 and w[-1] in "sx" else w for w in words]


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", _plain(text)).strip("-")


@cache
def foods() -> dict[str, Food]:
    with (DATA / "foods.csv").open(encoding="utf-8") as file:
        return {
            slug(r["fr"]): Food(slug(r["fr"]), r["fr"], r["en"], r["aisle"])
            for r in csv.DictReader(file, delimiter=";")
        }


@cache
def _keeping() -> dict[str, tuple[str, int | None]]:
    with (DATA / "keeping.csv").open(encoding="utf-8") as file:
        return {
            r["food"] if r["food"].startswith("aisle:") else slug(r["food"]): (r["place"], int(r["days"]) if r["days"] else None)
            for r in csv.DictReader(file, delimiter=";")
        }


def keeping(food: str | None) -> tuple[str, int | None]:
    """Where a food goes once bought, and for how many days. A cautious guess, unopened;
    None when it keeps so long that asking would only annoy."""
    if food not in foods():
        return "pantry", None
    return _keeping().get(food) or _keeping()[f"aisle:{foods()[food].aisle}"]


@cache
def _names() -> dict[tuple[str, ...], str]:
    """Every known name, as words, to its food."""
    names: dict[tuple[str, ...], str] = {}
    with (DATA / "foods.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file, delimiter=";"))
    # Main names first: another food's synonym never replaces them.
    for main in (True, False):
        for r in rows:
            for name in [r["fr"], r["en"]] if main else r["aliases"].split("|"):
                key = tuple(_words(name))
                if key:
                    names.setdefault(key, slug(r["fr"]))
    return names


def mentioned(text: str) -> set[str]:
    """Every food named anywhere in `text`, longest names first: "pâte feuilletée pur beurre"
    names butter too. For warnings only: too eager to say what a line is."""
    words, found, start = _words(text), set(), 0
    while start < len(words):
        for end in range(len(words), start, -1):
            if food := _names().get(tuple(words[start:end])):
                found.add(food)
                start = end - 1
                break
        start += 1
    return found


# Words that may stand before a food without changing what it is.
_BEFORE = set(_words("""
    beau bel belle bon bonne gros grosse petit petite grand grande jeune joli jolie mini moyen moyenne
    entier entiere frais fraiche sec seche fin fine epais epaisse vrai pur pure bio biologique fermier
    premier nouveau nouvelle reste restant environ facultatif type style demi
    filet cuisse aile escalope haut blanc coeur pave dos queue tranche rondelle lamelle morceau de bout
    dés cube copeau eclat brisure miette grain graine poudre puree coulis mousse chair pulpe jus zeste
    ecorce extrait arome essence quartier rouelle rouleau boule feuille branche brin bouquet gousse tete
    pied tige botte pousse barre carre plaque sachet boite pot brique bocal paquet paupiette hache
    cuisiner pur puree cuit cru rape emince hache fondu surgele congele grille
    fresh large small medium big ripe whole ground grated chopped diced minced sliced dried frozen
    cooked raw boneless skinless freshly finely roughly organic extra virgin lean unsweetened plain
    piece slice pinch can tin jar clove cup breast thigh fillet
"""))


# "steak végétal", "bacon vegan": not what the food's name says.
_SUBSTITUTE = set(_words("végétal végétale vegan végane végétarien végétarienne plant"))


def substitute(text: str) -> bool:
    """"Bolognaise végétale": the animal it names is not in it."""
    return bool(_SUBSTITUTE & set(_words(text)))


def find_food(text: str, extra: dict[str, str] | None = None) -> str | None:
    """The food named first in `text`, by its longest known name.

    `extra` holds a household's own corrections: phrase (see `phrase_key`) to food.
    """
    words = _words(text)
    if extra and (known := extra.get(" ".join(words))):
        return known
    for start in range(len(words)):
        for end in range(len(words), start, -1):
            if food := _names().get(tuple(words[start:end])):
                if _SUBSTITUTE & set(words[end:]) and foods()[food].aisle in ("meat", "fish", "dairy"):
                    return None
                # "pâte à sucre" is not pasta: a dough we do not know stays unknown.
                if food == "pates" and re.search(r"\bpate (?:a|de|d')", _plain(text)):
                    return None
                return food
        if words[start] not in _BEFORE and not words[start].isdigit():
            return None  # an unknown word could change the meaning: ask, do not guess
    return None


def phrase_key(text: str) -> str:
    return " ".join(_words(text))


# ------------------------------------------------------- quantities and units

_FRACTIONS = {"½": 0.5, "⅓": 1 / 3, "⅔": 2 / 3, "¼": 0.25, "¾": 0.75, "⅛": 0.125, "⅕": 0.2}
_NUMBER_WORDS = {
    "un demi": 0.5, "une demi": 0.5, "une demie": 0.5, "demi": 0.5, "demie": 0.5, "half a": 0.5,
    "half": 0.5, "une dizaine de": 10, "une dizaine d'": 10, "une douzaine de": 12,
    "une douzaine d'": 12, "une quinzaine de": 15, "une vingtaine de": 20,
    "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7,
    "huit": 8, "neuf": 9, "dix": 10, "douze": 12, "a": 1, "an": 1, "one": 1, "two": 2,
    "three": 3, "four": 4, "five": 5, "eight": 8, "ten": 10,
}
_FRAC = "[" + "".join(_FRACTIONS) + "]"
_NUM = (
    rf"(?:\d+\s+\d+\s*/\s*\d+|\d+\s*/\s*\d+|\d{{1,3}}(?:[ \u202f]\d{{3}})+(?!\d)"
    rf"|\d+(?:[.,]\d+)?\s?{_FRAC}|\d+[.,]\d+|\d+|{_FRAC})"
)
_NUM_WORD = "(?:" + "|".join(sorted(map(re.escape, _NUMBER_WORDS), key=len, reverse=True)) + r")(?<=')|(?:" + (
    "|".join(sorted(map(re.escape, _NUMBER_WORDS), key=len, reverse=True)) + r")\b"
)
_APPROX = r"(?:environ|env\.?|about|approx\.?|à peu près|~|±)\s*"

_QUANTITY = re.compile(
    rf"^(?:{_APPROX})?(?:(?:une?|a)\s+(?={_NUM}))?(?P<n>{_NUM}|{_NUM_WORD})"
    rf"(?:\s*(?:-|–|à|a|ou|to|or)\s*(?P<m>{_NUM})(?![\d/]))?",
    re.I,
)
_VAGUE = re.compile(r"^(?:quelques?|some|a few|un peu|du|de la|des|de l'|de|d')\s*", re.I)

# Unit -> the ways to write it. Order does not matter: the longest match wins.
_UNITS = {
    "kg": "kg|kgs|kilo|kilos|kilogramme|kilogrammes",
    "g": "g|gr|grs|gramme|grammes|gram|grams",
    "mg": "mg",
    "l": "l|litre|litres|liter|liters",
    "dl": "dl",
    "cl": "cl|cls",
    "ml": "ml",
    "tbsp": "c. à soupe|c à soupe|c.à soupe|c. à s.|c.à.s.|c.à.s|c.a.s|c. à s|c à s|cas|càs|cs|c.s.|cc à soupe"
            "|cuillère à soupe|cuillères à soupe|cuillerée à soupe|cuillerées à soupe|cuil. à soupe|cuil à soupe"
            "|cuillère soupe|cuillères soupe|cuillère a soupe|cuillères a soupe|cuillère de soupe|cuil. à s."
            "|tbsp|tablespoon|tablespoons|tbs|cuillère|cuillères|cuillerée|cuillerées",
    "tsp": "c. à café|c à café|c.à café|c. à c.|c.à.c.|c.à.c|c.a.c|c. à c|c à c|cac|càc|cc|c.c."
           "|cuillère à café|cuillères à café|cuillerée à café|cuillerées à café|cuil. à café|cuil à café"
           "|cuillère café|cuillères café|cuillère a café|cuillères a café|cuillère à thé|cuillères à thé"
           "|c. à thé|cuil. à c.|petite cuillère|petites cuillères|tsp|teaspoon|teaspoons",
    "cup": "cup|cups|tasse|tasses|mug|mugs|bol|bols",
    "oz": "oz|ounce|ounces",
    "lb": "lb|lbs|pound|pounds|livre|livres",
    "glass": "verre|verres|verre à moutarde|petit verre|petits verres|verre à liqueur|glass|glasses",
    "pinch": "pincée|pincées|pinc.|pinch|pinches|pointe de couteau|pointe|pointes",
    "clove": "gousse|gousses|gou.|clove|cloves",
    "sprig": "grappe|grappes|brin|brins|branche|branches|branchette|branchettes|tige|tiges|sprig|sprigs|stalk|stalks",
    "leaf": "feuille|feuilles|leaf|leaves",
    "slice": "tranche|tranches|tran.|rondelle|rondelles|lamelle|lamelles|slice|slices|part|parts|portion|portions|rond|ronds",
    "piece": "morceau|morceaux|bout|bouts|pièce|pièces|piece|pieces|dés|cubes|pavé|pavés",
    "can": "boîte|boîtes|boite|boites|bte|conserve|conserves|can|cans|tin|tins",
    "jar": "pot|pots|bocal|bocaux|jar|jars",
    "packet": "sachet|sachets|sac.|sach.|paquet|paquets|packet|packets|pack|barquette|barquettes|dose|doses|sac|sacs",
    "carton": "brique|briques|briquette|briquettes|carton|cartons",
    "bottle": "bouteille|bouteilles|bottle|bottles|canette|canettes",
    "bunch": "bouquet|bouquets|bou.|botte|bottes|bunch|bunches",
    "handful": "poignée|poignées|handful|handfuls",
    "cube": "cube|cubes|carré|carrés|square|squares",
    "bar": "tablette|tablettes|plaquette|plaquettes|plaque|plaques",
    "drizzle": "filet|filets|trait|traits|giclée|larme|drizzle|dash",
    "drop": "goutte|gouttes|drop|drops",
    "capful": "bouchon|bouchons|capful",
    "knob": "noix|noisette|noisettes|knob",
    "ladle": "louche|louches|ladle",
    "ball": "boule|boules|ball|balls",
    "roll": "rouleau|rouleaux|bûche|buche|bloc|blocs",
    "stick": "bâton|bâtons|stick|sticks",
    "head": "tête|têtes|head|heads",
    "zest": "zeste|zestes",
    "cm": "cm",
}
UNITS = frozenset(_UNITS)
_UNIT_OF = {_plain(form): unit for unit, forms in _UNITS.items() for form in forms.split("|")}
_UNIT = "|".join(sorted((re.escape(u) for u in _UNIT_OF), key=len, reverse=True))
_SIZE = (
    r"(?:(?:bonnes?|bons?|grosses?|gros|petites?|petits?|belles?|beaux?|beau|grandes?|grands?|généreuses?"
    r"|genereuses?|large|small|big|heaped|demi)\s+)*"
)
_UNIT_AT = re.compile(rf"^(?P<size>{_SIZE})(?P<u>{_UNIT})(?![a-z0-9])\.?", re.I)
_MEASURES = {"kg", "g", "mg", "l", "dl", "cl", "ml", "tbsp", "tsp", "oz", "lb", "cm"}
# "2 boîtes de 400 g de tomates", "1 boîte d'environ 250 g de…": the size of the container.
_CONTAINED = re.compile(
    rf"^(?:de |d'|of )?(?:{_APPROX})?{_NUM}\s*(?:kg|gr?|grammes?|cl|ml|dl|l)\b\s*", re.I
)
_SIZE_AT_END = re.compile(
    rf"\s(?:de |d'|of )(?:{_APPROX})?{_NUM}\s*(?:kg|gr?|grammes?|cl|ml|dl|l|cm)(?: environ)?$", re.I
)
_AT_END = re.compile(
    rf"^(?P<food>\D+?)\s*(?:[:(–-]|\s)\s*(?P<q>{_NUM}\s*(?:{_UNIT})?)\s*\)?$", re.I
)
_LINK = re.compile(r"^(?:de la |de l'|du |des |de |d'|of |en )", re.I)
_FRUIT_PART = re.compile(
    r"^(?:le |les |the )?(?:jus|zestes?|juice|zest)(?: (?:et|and) (?:le |les |the )?(?:jus|zestes?|juice|zest))?"
    r" (?:de |d'|of )(?=(?:un|une|deux|trois|a|an|one|two|½|\d))", re.I
)


def _number(text: str) -> float:
    text = _plain(text.strip()).replace("\u202f", " ") if text not in _FRACTIONS else text
    if (word := _NUMBER_WORDS.get(text)) is not None:
        return word
    total = 0.0
    for sign, value in _FRACTIONS.items():
        if sign in text:
            total, text = value, text.replace(sign, "").strip()
    if m := re.fullmatch(r"(?:(\d+)\s+)?(\d+)\s*/\s*(\d+)", text):
        return (int(m[1] or 0) + int(m[2]) / int(m[3])) if int(m[3]) else 0.0
    if re.fullmatch(r"\d{1,3}(?: \d{3})+", text):
        text = text.replace(" ", "")
    return total + (float(text.replace(",", ".")) if text else 0.0)


def _is_food_start(text: str, unit_word: str) -> bool:
    """`noix de coco` and `filet de porc` name a food; `noix de beurre` is an amount."""
    words = _words(text)
    first = _words(unit_word)
    if not first or words[: len(first)] != first:
        return False
    return any(tuple(words[:end]) in _names() for end in range(len(words), len(first), -1))


def read(raw: str, extra: dict[str, str] | None = None) -> Line:
    raw = re.sub(r"\s+", " ", raw.replace("\u00a0", " ")).strip()
    raw = re.sub(r"^[-•*·–]\s*", "", raw)
    line = Line(raw)
    if raw.endswith(":") and not re.match(_NUM, raw):
        line.status = "heading"
        return line

    text, offset = raw, 0
    if m := _FRUIT_PART.match(text):
        text, offset = text[m.end():], m.end()

    if m := _QUANTITY.match(text):
        line.quantity = round(_number(m["n"]), 4)
        if m["m"]:
            line.quantity_max = round(_number(m["m"]), 4)
        line.start = offset + m.start("n")
        line.end = offset + (m.end("m") if m["m"] else m.end("n"))
        text = text[m.end():].lstrip()
    elif m := _AT_END.match(text):
        inner = _QUANTITY.match(m["q"])
        line.quantity = round(_number(inner["n"]), 4)
        line.start, line.end = m.start("q"), m.start("q") + inner.end("n")
        if u := _UNIT_AT.match(_plain(m["q"][inner.end():].strip())):
            line.unit = _UNIT_OF[u["u"].lower()]
        text = m["food"]
    else:
        text = _VAGUE.sub("", text, count=1)

    # Printed plurals: "Œuf(s)", "poireau(x)", "Zeste(s)s".
    text = re.sub(r"\((?:s|x|e|es)\)s?", "", text)

    if line.unit is None:
        text = re.sub(r"^\([^)]*\)\s*", "", text)  # "1 (14 oz) can of tomatoes"
        plain = _plain(text)
        m = _UNIT_AT.match(plain)
        if m and not _is_food_start(text[m.start("u"):], text[m.start("u"):m.end("u")]):
            line.unit = _UNIT_OF[m["u"].lower()]
            # `text` and `plain` differ in length when there is a ligature: cut by words.
            text = text[len(text) - len(plain) + m.end():] if len(text) == len(plain) else plain[m.end():]
            text = re.sub(r"^\s*\([^)]*\)", "", text).strip()
            if line.unit not in _MEASURES:
                text = _CONTAINED.sub("", text)
            text = re.sub(r"^\s*\([^)]*\)", "", text).strip()

    if line.quantity == 0:  # some sites print "0 Sel" for "some salt"
        line.quantity = line.start = line.end = None

    text = _LINK.sub("", text.strip())
    if line.quantity and re.search(r"\bet demie?\b", text, re.I):
        line.quantity += 0.5
        line.start = line.end = None

    # "1 carotte de 70 g": the size of one piece.
    if line.unit not in _MEASURES:
        text = _SIZE_AT_END.sub("", text)

    # Alternatives and comments come after the food.
    head = re.split(r"\s*(?:\(|,|;| ou | or | pour | for | \+ )", text, maxsplit=1)[0]
    line.phrase = (head or text).strip(" .:-")
    line.food = find_food(line.phrase, extra)
    if line.unit == "can" and line.food == "tomate":
        line.food = "tomate-en-conserve"
    if line.unit == "knob" and line.food and (line.food.startswith("noix") or line.food == "saint-jacques"):
        line.unit = None  # "45 noix Noix de pécan"
    # A number left over means that the amount is not fully understood.
    leftover = re.search(r"\d", re.sub(r"\([^)]*\)|\bT\d{2,3}\b", "", head, flags=re.I))  # T45: a flour grade
    unseen = line.quantity is None and re.search(rf"\b{_NUM}\s*(?:{_UNIT})\b", _plain(raw))
    if line.food and not leftover and not unseen:
        line.status = "read"
    return line


def split(raw: str) -> list[str]:
    """One line can hold several ingredients: "Sel, poivre", "180 g de sucre + 300 g d'eau"."""
    raw = re.sub(r"\s+", " ", raw.replace("\u00a0", " ")).strip()
    parts = re.split(r"\s+\+\s+", raw)
    if len(parts) > 1 and all(_QUANTITY.match(p) for p in parts):
        return parts
    if re.search(r"\d", raw) or raw.endswith(":"):
        return [raw]
    if _words(raw) == ["sel", "poivre"]:
        return ["Sel", "Poivre"]
    listed = re.sub(r"^[^:,]{3,30}\s:\s", "", raw)  # "Épices : cumin, curry"
    parts = [p for p in re.split(r"\s*(?:,|;| et (?!demi)| and |/)\s*", listed) if p]
    if len(parts) > 1 and all(len(_words(p)) <= 4 and _starts_with_food(p) for p in parts):
        return [p[0].upper() + p[1:] for p in parts]
    return [raw]


def _starts_with_food(text: str) -> bool:
    words = _words(_VAGUE.sub("", text, count=1))
    return any(tuple(words[:end]) in _names() for end in range(len(words), 0, -1))
