"""Canonical stadium names via string similarity — no hardcoded alias list."""

from __future__ import annotations

import csv
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

# Merge when similarity meets or exceeds this (0–1).
SIMILARITY_THRESHOLD = 0.86

_STOPWORDS = frozenset(
    {
        "stadium",
        "cricket",
        "international",
        "association",
        "ground",
        "sports",
        "academy",
        "complex",
        "the",
        "and",
        "shri",
        "st",
        "ground",
        "park",
        "oval",
    }
)

_CITY_ALIASES = {
    "bangalore": "bengaluru",
    "bengaluru": "bengaluru",
    "madras": "chennai",
    "chennai": "chennai",
    "bombay": "mumbai",
    "mumbai": "mumbai",
    "calcutta": "kolkata",
    "kolkata": "kolkata",
    "chandigarh": "chandigarh",
    "mohali": "mohali",
}


def _fix_punctuation(venue: str) -> str:
    return venue.replace("M.Chinnaswamy", "M Chinnaswamy").strip()


def _normalize_city(city: str) -> str:
    city = city.strip().lower()
    return _CITY_ALIASES.get(city, city)


def _comparison_key(text: str) -> str:
    text = _fix_punctuation(text).lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _significant_tokens(text: str) -> set[str]:
    return {t for t in _comparison_key(text).split() if t not in _STOPWORDS and len(t) > 2}


def _cities_compatible(city_a: str, city_b: str) -> bool:
    if not city_a or not city_b:
        return True
    a, b = _normalize_city(city_a), _normalize_city(city_b)
    if a == b:
        return True
    return SequenceMatcher(None, a, b).ratio() >= 0.88


def _sequence_similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def _token_similarity(a: str, b: str) -> float:
    ta, tb = _significant_tokens(a), _significant_tokens(b)
    if not ta or not tb:
        return 0.0
    overlap = len(ta & tb)
    return overlap / len(ta | tb)


def venue_similarity(name_a: str, name_b: str, city_a: str = "", city_b: str = "") -> float:
    """Score how likely two labels refer to the same stadium."""
    if not _cities_compatible(city_a, city_b):
        return 0.0

    key_a, key_b = _comparison_key(name_a), _comparison_key(name_b)
    if key_a == key_b:
        return 1.0

    seq = _sequence_similarity(key_a, key_b)
    tok = _token_similarity(name_a, name_b)

    # "Eden Gardens" vs "Eden Gardens, Kolkata"
    if key_a.startswith(key_b + " ") or key_b.startswith(key_a + " "):
        seq = max(seq, 0.94)
    if name_a.split(",")[0].strip() == name_b.split(",")[0].strip():
        seq = max(seq, 0.95)

    # One label is a shorter prefix of the other (common in this dataset).
    short, long = (key_a, key_b) if len(key_a) <= len(key_b) else (key_b, key_a)
    if long.startswith(short) and len(short) / len(long) >= 0.55:
        seq = max(seq, 0.92)

    return max(seq, tok * 0.95)


class VenueRegistry:
    """Maps raw venue strings to an existing canonical name learned from the data."""

    def __init__(self, raw_to_canonical: dict[str, str]) -> None:
        self._raw_to_canonical = raw_to_canonical

    def normalize(self, venue: str, city: str = "") -> str:
        venue = _fix_punctuation(venue)
        city = city.strip()
        if venue in self._raw_to_canonical:
            return self._raw_to_canonical[venue]
        # Strip ", City" when city matches and base was registered under another spelling.
        if city and venue.endswith(f", {city}"):
            base = venue[: -(len(city) + 2)].strip()
            if base in self._raw_to_canonical:
                return self._raw_to_canonical[base]
        return venue

    @classmethod
    def from_venue_counts(
        cls,
        venue_counts: list[tuple[str, str, int]],
        threshold: float = SIMILARITY_THRESHOLD,
    ) -> VenueRegistry:
        """
        Build registry by processing frequent names first; similar labels merge into
        the most common existing canonical.
        """
        # Collapse (venue, city) rows into one row per venue string (keep dominant city).
        per_venue: dict[str, tuple[str, int]] = {}
        for venue, city, count in venue_counts:
            venue = _fix_punctuation(venue)
            prev_city, prev_count = per_venue.get(venue, ("", 0))
            if count > prev_count:
                per_venue[venue] = (city, count)
            else:
                per_venue[venue] = (prev_city, prev_count + count)

        ranked = sorted(
            ((venue, city, total) for venue, (city, total) in per_venue.items()),
            key=lambda row: row[2],
            reverse=True,
        )

        canonicals: list[tuple[str, str]] = []  # (canonical_name, city)
        raw_to_canonical: dict[str, str] = {}

        for venue, city, _count in ranked:
            best_score = 0.0
            best_canonical = venue
            for canonical, canonical_city in canonicals:
                score = venue_similarity(venue, canonical, city, canonical_city)
                if score > best_score:
                    best_score = score
                    best_canonical = canonical

            if best_score >= threshold and best_canonical != venue:
                raw_to_canonical[venue] = best_canonical
            else:
                canonicals.append((venue, city))
                raw_to_canonical[venue] = venue

        return cls(raw_to_canonical)

    @classmethod
    def from_csv(cls, data_path: Path, threshold: float = SIMILARITY_THRESHOLD) -> VenueRegistry:
        counts: Counter[tuple[str, str]] = Counter()
        seen_matches: set[str] = set()
        with data_path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                match_id = row["match_id"]
                if match_id in seen_matches:
                    continue
                seen_matches.add(match_id)
                venue = _fix_punctuation(row["venue"].strip())
                city = row["city"].strip()
                counts[(venue, city)] += 1
        venue_counts = [(venue, city, count) for (venue, city), count in counts.items()]
        return cls.from_venue_counts(venue_counts, threshold=threshold)


def build_venue_normalization_report(
    raw_venues: set[str],
    city_by_venue: dict[str, str],
    registry: VenueRegistry,
) -> list[dict[str, str]]:
    """Return mapping rows for venues that change under normalization."""
    rows = []
    for raw in sorted(raw_venues):
        city = city_by_venue.get(raw, "")
        canonical = registry.normalize(raw, city)
        if canonical != raw:
            rows.append({"raw": raw, "canonical": canonical, "city": city})
    return rows
