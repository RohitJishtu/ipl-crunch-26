"""Shared numeric and cricket-specific helper functions."""

from __future__ import annotations


def to_int(value: str | None) -> int:
    if value is None or value == "":
        return 0
    try:
        return int(float(value))
    except ValueError:
        return 0


def safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def pct(numerator: float, denominator: float) -> float:
    return safe_div(numerator, denominator) * 100


def cap_score(value: float, benchmark: float, cap: float = 100.0) -> float:
    return min(cap, safe_div(value, benchmark) * cap)


def phase_for_over(over: int) -> str:
    if over <= 5:
        return "Powerplay"
    if over <= 14:
        return "Middle Overs"
    return "Death Overs"


def is_wicket_credited(kind: str) -> bool:
    non_bowler_wickets = {
        "",
        "run out",
        "retired hurt",
        "retired out",
        "obstructing the field",
    }
    return kind not in non_bowler_wickets

