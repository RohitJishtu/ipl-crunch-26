"""Export CSV and JSON artifacts."""

from __future__ import annotations

import csv
import json

from .paths import OUTPUTS_DIR


def _write_csv(path_name: str, rows: list[dict]) -> None:
    if not rows:
        return
    with (OUTPUTS_DIR / path_name).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def write_outputs(results: dict) -> None:
    OUTPUTS_DIR.mkdir(exist_ok=True)
    (OUTPUTS_DIR / "analysis_summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    _write_csv("top_batters.csv", results["top_batters"])
    _write_csv("top_bowlers.csv", results["top_bowlers"])
    _write_csv("batter_leaderboard.csv", results["batter_leaderboard"])
    _write_csv("bowler_leaderboard.csv", results["bowler_leaderboard"])
    _write_csv("chase_master.csv", results["chase_master"])
    _write_csv("defense_master.csv", results["defense_master"])
    _write_csv("mvp_leaderboard.csv", results["mvp_leaderboard"])
    _write_csv("team_win_streaks.csv", results["streaks"]["team_win_streaks"])
    _write_csv("batter_50_streaks.csv", results["streaks"]["batter_50_streaks"])
    _write_csv("bowler_spell_streaks.csv", results["streaks"]["bowler_spell_streaks"])
    _write_csv("win_driver_sample.csv", results["win_driver"]["sample_rows"])

    mappings = results["venue_normalization"]["mappings"]
    if mappings:
        with (OUTPUTS_DIR / "venue_aliases.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["raw", "canonical", "city"])
            writer.writeheader()
            writer.writerows(mappings)

    team_mappings = results["team_normalization"]["mappings"]
    if team_mappings:
        with (OUTPUTS_DIR / "team_aliases.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["raw", "canonical"])
            writer.writeheader()
            writer.writerows(team_mappings)
