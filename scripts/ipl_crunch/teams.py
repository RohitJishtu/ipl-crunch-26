"""Canonical IPL franchise names — merges renames and spelling variants."""

from __future__ import annotations

import csv
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

from .paths import DATA_PATH

SIMILARITY_THRESHOLD = 0.88

# Known franchise renames / spelling variants (raw -> canonical).
EXPLICIT_ALIASES: dict[str, str] = {
    "Kings XI Punjab": "Punjab Kings",
    "Delhi Daredevils": "Delhi Capitals",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Rising Pune Supergiant": "Rising Pune Supergiants",
    "Rising Pune Supergiants": "Rising Pune Supergiants",
}


def _comparison_key(name: str) -> str:
    text = name.strip().lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def team_similarity(name_a: str, name_b: str) -> float:
    key_a, key_b = _comparison_key(name_a), _comparison_key(name_b)
    if key_a == key_b:
        return 1.0
    if key_a in key_b or key_b in key_a:
        return 0.93
    return SequenceMatcher(None, key_a, key_b).ratio()


class TeamRegistry:
    """Maps raw team labels to a canonical franchise name."""

    def __init__(self, raw_to_canonical: dict[str, str]) -> None:
        self._raw_to_canonical = raw_to_canonical

    def normalize(self, team: str) -> str:
        team = team.strip()
        if not team:
            return team
        if team in EXPLICIT_ALIASES:
            return EXPLICIT_ALIASES[team]
        return self._raw_to_canonical.get(team, team)

    @classmethod
    def from_team_counts(
        cls,
        team_counts: list[tuple[str, int]],
        threshold: float = SIMILARITY_THRESHOLD,
    ) -> TeamRegistry:
        ranked = sorted(team_counts, key=lambda row: row[1], reverse=True)
        canonicals: list[str] = []
        raw_to_canonical: dict[str, str] = {}

        for team, _count in ranked:
            if team in EXPLICIT_ALIASES:
                canonical = EXPLICIT_ALIASES[team]
                raw_to_canonical[team] = canonical
                if canonical not in canonicals:
                    canonicals.append(canonical)
                continue

            best_score = 0.0
            best_canonical = team
            for canonical in canonicals:
                score = team_similarity(team, canonical)
                if score > best_score:
                    best_score = score
                    best_canonical = canonical

            if best_score >= threshold and best_canonical != team:
                raw_to_canonical[team] = best_canonical
            else:
                canonicals.append(team)
                raw_to_canonical[team] = team

        return cls(raw_to_canonical)

    @classmethod
    def from_csv(cls, data_path: Path = DATA_PATH, threshold: float = SIMILARITY_THRESHOLD) -> TeamRegistry:
        counts: Counter[str] = Counter()
        seen_matches: set[str] = set()
        with data_path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                match_id = row["match_id"]
                if match_id in seen_matches:
                    continue
                seen_matches.add(match_id)
                for key in ("team1", "team2", "toss_winner", "winner"):
                    value = row.get(key, "").strip()
                    if value:
                        counts[value] += 1
        return cls.from_team_counts(list(counts.items()), threshold=threshold)


def build_team_normalization_report(registry: TeamRegistry) -> list[dict[str, str]]:
    rows = []
    for raw, canonical in sorted(registry._raw_to_canonical.items()):
        if raw != canonical:
            rows.append({"raw": raw, "canonical": canonical})
    return rows
