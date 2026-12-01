"""Exploration (0.60.137, D-O-150): country responsible for a task, shown as a flag at the start of its line.

Codes are ISO 3166-1 alpha-2; the flag is a local SVG (`static/img/flags/<code>.svg`, no emoji: Windows shows
emoji flags as two letters). Import accepts the code or the name in French or English, accents ignored.
0.60.138 (D-O-151): a task may have several countries (« CA, CH »); a tag at the start of a title -- [Ca], [Sa],
[Ca+Sa], [CH], [France] -- becomes the country and leaves the title (Sa = Switzerland, JP's convention).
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


# Tags of a title that are not a code or a name of COUNTRIES (normalised, lower case).
TAGS = {"sa": "CH", "sui": "CH", "swiss": "CH", "suisse": "CH"}
TAG_RE = re.compile(r"^\s*\[\s*([^\]\[]{1,60}?)\s*\]\s*")
SPLIT_RE = re.compile(r"\s*[,;+/&]\s*")


def tag_key(text):
    return TAGS.get(_norm(text)) or country_key(text) or None


def countries_key(value):
    """'CA, CH', 'Canada + Suisse', ['CA', 'ch'] -> 'CA, CH' (order kept, no repeat); '' -> ''; one unknown -> None."""
    parts = value if isinstance(value, (list, tuple)) else SPLIT_RE.split(str(value or "").strip())
    codes = []
    for part in parts:
        if not str(part or "").strip():
            continue
        code = country_key(part) or TAGS.get(_norm(part))
        if not code:
            return None
        if code not in codes:
            codes.append(code)
    return ", ".join(codes)


def codes(value):
    return [c for c in SPLIT_RE.split(str(value or "")) if c]


def split_title(title):
    """'[Ca+Sa] Essais' -> (['CA', 'CH'], 'Essais'); a title without a known tag -> ([], title unchanged)."""
    m = TAG_RE.match(str(title or ""))
    if not m:
        return [], title
    found = [tag_key(part) for part in SPLIT_RE.split(m.group(1)) if part.strip()]
    rest = str(title)[m.end():].strip()
    if not found or None in found or not rest:
        return [], title
    return list(dict.fromkeys(found)), rest


def listing():
    return [{"code": c, "fr": fr, "en": en} for c, (fr, en, _more) in COUNTRIES.items()]


def label(code):
    entry = COUNTRIES.get(code or "")
    return entry[0] if entry else ""


# Migration exploration 4 (0.60.138): the tags already written at the start of titles. SQL only (a migration is one
# script); the usual spellings, case ignored; a title that is only a tag is left as it is. Writes do the rest.
_TAG_SQL = (("[ca+sa]", "CA, CH"), ("[sa+ca]", "CH, CA"), ("[ca + sa]", "CA, CH"), ("[sa + ca]", "CH, CA"),
            ("[ca/sa]", "CA, CH"), ("[ca,sa]", "CA, CH"), ("[ca, sa]", "CA, CH"), ("[ca]", "CA"), ("[sa]", "CH"),
            ("[ch]", "CH"))
MIGRATION_SQL = "\n".join(
    "UPDATE exploration_tasks SET country = CASE WHEN country = '' THEN '{c}' ELSE country END, "
    "title = ltrim(substr(title, {n})) WHERE lower(substr(title, 1, {k})) = '{t}' "
    "AND length(ltrim(substr(title, {n}))) > 0;".format(c=c, n=len(t) + 1, k=len(t), t=t) for t, c in _TAG_SQL)
