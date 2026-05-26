"""Write markdown analysis report."""

from __future__ import annotations

from .paths import REPORTS_DIR
from .tables import markdown_table


def write_report(results: dict) -> None:
    REPORTS_DIR.mkdir(exist_ok=True)
    phase_rows = [
        {
            "phase": phase,
            "winner_run_rate": values["winner_run_rate"],
            "loser_run_rate": values["loser_run_rate"],
            "run_rate_gap": values["run_rate_gap"],
            "winner_wickets_per_innings": values["winner_wickets_per_innings"],
            "loser_wickets_per_innings": values["loser_wickets_per_innings"],
        }
        for phase, values in results["phase_summary"].items()
    ]
    toss_decision_rows = [
        {
            "decision": decision,
            "matches": results["toss"]["decision_counter"][decision],
            "toss_winner_wins": results["toss"]["decision_wins"].get(decision, 0),
            "win_rate": results["toss"]["decision_rates"][decision],
        }
        for decision in sorted(results["toss"]["decision_counter"])
    ]
    top_mvp = results["mvp_leaderboard"][0] if results["mvp_leaderboard"] else None
    mvp_line = (
        f"- Top MVP by composite rating: **{top_mvp['player']}** "
        f"({top_mvp['mom_awards']} MOM awards, {top_mvp['mom_win_rate']:.1f}% in winning teams)."
        if top_mvp
        else "- MVP leaderboard unavailable."
    )
    report = f"""# IPL Crunch '26 Analysis Report

## Dataset

- Source file: `data/att_0_1778303821_c3a907.csv`
- Rows: {results["row_count"]:,} ball-by-ball records
- Matches: {results["match_count"]:,}
- Seasons: {results["season_count"]:,} ({results["seasons"][0]} to {results["seasons"][-1]})
- Columns: {", ".join(f"`{c}`" for c in results["columns"])}
- Venues: {results["venue_normalization"]["raw_venue_count"]} raw labels consolidated to **{results["venue_normalization"]["canonical_venue_count"]}** canonical stadium names (see `outputs/venue_aliases.csv`).
- Teams: {results["team_normalization"]["raw_team_count"]} raw franchise labels consolidated to **{results["team_normalization"]["canonical_team_count"]}** canonical teams (see `outputs/team_aliases.csv`).

## Question Strategy

1. **Do teams that win the toss actually win more matches?** Use one row per `match_id`, compare `toss_winner` with `winner`, and segment by `toss_decision`.
2. **Which phase impacts victory most?** Classify `over` into Powerplay (0-5), Middle Overs (6-14), and Death Overs (15+), then compare run rate and wickets for winner innings vs loser innings.
3. **Who are the top batters and bowlers?** Aggregate `runs_batter`, legal balls, boundaries, dismissals, bowler wickets, and bowler runs conceded across seasons.
4. **What hidden pattern is visible?** Use venue and chase/bat-first splits to identify conditions where match outcome patterns are unusually strong.

## Executive Findings

- Toss winners won **{results["toss"]["win_rate"]:.1f}%** of decided matches ({results["toss"]["wins"]:,} of {results["toss"]["matches"]:,}).
- Chasing sides won **{results["win_mode"]["chase_win_rate"]:.1f}%** of decided matches, while defending sides won **{results["win_mode"]["bat_first_win_rate"]:.1f}%**.
- {results["surprise"]}
{mvp_line}

## Toss Decision

{markdown_table(toss_decision_rows, [("decision", "Toss decision"), ("matches", "Matches"), ("toss_winner_wins", "Toss winner wins"), ("win_rate", "Win rate %")])}

## Phase Impact

{markdown_table(phase_rows, [("phase", "Phase"), ("winner_run_rate", "Winner RR"), ("loser_run_rate", "Loser RR"), ("run_rate_gap", "RR gap"), ("winner_wickets_per_innings", "Winner wickets/inn"), ("loser_wickets_per_innings", "Loser wickets/inn")])}

## Top Batters By Runs

{markdown_table(results["top_batters"], [("player", "Player"), ("runs", "Runs"), ("balls", "Balls"), ("strike_rate", "SR"), ("average", "Avg"), ("fours", "4s"), ("sixes", "6s"), ("matches", "Matches")], 10)}

## Top Bowlers By Wickets

{markdown_table(results["top_bowlers"], [("player", "Player"), ("wickets", "Wickets"), ("overs", "Overs"), ("runs", "Runs conceded"), ("economy", "Economy"), ("strike_rate", "Bowling SR"), ("matches", "Matches")], 10)}

## Player of the Match Leaders

{markdown_table(results["mvp_leaderboard"], [("player", "Player"), ("mom_awards", "MOM awards"), ("mom_in_wins", "MOM in wins"), ("mom_win_rate", "Win-team %"), ("mvp_rating", "MVP rating")], 10)}

## Venue Chase Pattern

Venues with at least 15 decided matches and the highest chase win rate:

{markdown_table(results["venue_chase"], [("venue", "Venue"), ("matches", "Matches"), ("chase_win_rate", "Chase win %")], 10)}

## Venue name normalization

Duplicate stadium labels in the source data are merged automatically using string similarity.

{markdown_table(results["venue_normalization"]["mappings"], [("raw", "Raw label"), ("canonical", "Canonical name"), ("city", "City")], 25)}

## Team name normalization

Franchise renames and spelling variants are merged to a single canonical label per team.

{markdown_table(results["team_normalization"]["mappings"], [("raw", "Raw label"), ("canonical", "Canonical name")], 25)}

## Notes

- Legal balls exclude wides and no-balls for run-rate, batting strike-rate, and bowling economy calculations.
- Bowler runs conceded exclude byes and leg byes.
- Bowler wickets exclude run outs, retirements, and obstructing the field.
"""
    (REPORTS_DIR / "ipl_crunch_analysis_report.md").write_text(report, encoding="utf-8")
