"""Comparing names of places written by different people."""

from ingredients import _plain, _words

plain = _plain

_GENERIC = set(_words("restaurant resto café bar brasserie bistrot bistro chez pizzeria crêperie "
                      "boulangerie pâtisserie traiteur sarl lyon paris marseille"))


def same_name(a: str, b: str) -> bool:
    """"Le Petit Lyon" and "Restaurant Le Petit Lyon": one holds every telling word of the other."""
    x, y = set(_words(a)), set(_words(b))
    x, y = x - _GENERIC or x, y - _GENERIC or y
    return bool(x and y) and (x <= y or y <= x)
