"""Exploration (0.60.137, D-O-150): country responsible for a task, shown as a flag at the start of its line.

Codes are ISO 3166-1 alpha-2; the flag is a local SVG (`static/img/flags/<code>.svg`, no emoji: Windows shows
emoji flags as two letters). Import accepts the code or the name in French or English, accents ignored.
"""
import re
import unicodedata

# code: (French name, English name, extra aliases)
COUNTRIES = {
    "CA": ("Canada", "Canada", ("can",)),
    "CH": ("Suisse", "Switzerland", ("che", "schweiz", "svizzera")),
    "US": ("États-Unis", "United States", ("usa", "etats unis", "united states of america")),
    "MX": ("Mexique", "Mexico", ("mex",)),
    "FR": ("France", "France", ("fra",)),
    "DE": ("Allemagne", "Germany", ("deu", "deutschland")),
    "IT": ("Italie", "Italy", ("ita", "italia")),
    "BE": ("Belgique", "Belgium", ("bel",)),
    "NL": ("Pays-Bas", "Netherlands", ("nld", "pays bas", "hollande")),
    "GB": ("Royaume-Uni", "United Kingdom", ("uk", "gbr", "royaume uni", "angleterre", "england")),
    "SE": ("Suède", "Sweden", ("swe", "suede")),
    "JP": ("Japon", "Japan", ("jpn",)),
    "CN": ("Chine", "China", ("chn",)),
    "IN": ("Inde", "India", ("ind",)),
}


def _norm(text):
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[\s_-]+", " ", text).strip().lower()


_LOOKUP = {}
for _code, (_fr, _en, _more) in COUNTRIES.items():
    for _alias in (_code, _fr, _en) + _more:
        _LOOKUP[_norm(_alias)] = _code


def country_key(value):
    """'Suisse', 'switzerland', 'ch' -> 'CH'; '' -> ''; unknown -> None."""
    wanted = _norm(value)
    if not wanted:
        return ""
    return _LOOKUP.get(wanted)


def listing():
    return [{"code": c, "fr": fr, "en": en} for c, (fr, en, _more) in COUNTRIES.items()]


def label(code):
    entry = COUNTRIES.get(code or "")
    return entry[0] if entry else ""
