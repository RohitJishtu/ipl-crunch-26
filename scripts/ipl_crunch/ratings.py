"""Player rating formulas shared by Python aggregation and dashboard JS."""

from __future__ import annotations

from .metrics import cap_score, pct, safe_div


def batter_win_contribution_rating(
    win_runs: float,
    total_runs: float,
    win_share: float,
    strike_rate: float,
    average: float,
) -> float:
    return (
        cap_score(win_runs, 3500) * 0.30
        + cap_score(safe_div(win_runs, max(total_runs, 1)) * 100, 65) * 0.20
        + cap_score(win_share, 18) * 0.25
        + cap_score(strike_rate, 155) * 0.15
        + cap_score(average, 45) * 0.10
    )


def batter_chase_rating(
    chase_runs: float,
    chase_sr: float,
    chase_average: float,
    chase_share: float,
) -> float:
    return (
        cap_score(chase_runs, 1800) * 0.35
        + cap_score(chase_sr, 155) * 0.25
        + cap_score(chase_average, 50) * 0.20
        + cap_score(chase_share, 18) * 0.20
    )


def bowler_win_contribution_rating(
    win_wickets: float,
    win_economy: float,
    win_balls: float,
    total_wickets: float,
) -> float:
    win_strike_rate = safe_div(win_balls, win_wickets)
    return (
        cap_score(win_wickets, 110) * 0.35
        + cap_score(9.0 - min(win_economy, 9.0), 3.0) * 0.25
        + cap_score(22 - min(win_strike_rate, 22), 8) * 0.20
        + cap_score(total_wickets, 190) * 0.20
    )


def bowler_defense_rating(
    defense_wickets: float,
    defense_economy: float,
    defense_balls: float,
) -> float:
    defense_strike_rate = safe_div(defense_balls, defense_wickets)
    return (
        cap_score(defense_wickets, 70) * 0.40
        + cap_score(9.0 - min(defense_economy, 9.0), 3.0) * 0.30
        + cap_score(22 - min(defense_strike_rate, 22), 8) * 0.20
        + cap_score(defense_balls, 1500) * 0.10
    )


def mvp_rating(mom_awards: int, mom_in_wins: int, mom_win_rate: float) -> float:
    """Composite Player-of-the-Match score for leaderboard ranking."""
    return (
        cap_score(mom_awards, 32) * 0.45
        + cap_score(mom_win_rate, 95) * 0.30
        + cap_score(mom_in_wins, 28) * 0.25
    )


def build_batter_row(name: str, values: dict, batter_match: dict, match_meta: dict, team_innings: dict) -> dict:
    win_runs = win_balls = win_dismissals = win_team_runs = 0
    chase_runs = chase_balls = chase_dismissals = chase_team_runs = 0
    for (player, match_id, batting_team), match_values in batter_match.items():
        if player != name:
            continue
        match = match_meta[match_id]
        if match["winner"] != batting_team:
            continue
        team_runs = team_innings[(match_id, batting_team)]["runs"]
        win_runs += match_values["runs"]
        win_balls += match_values["balls"]
        win_dismissals += match_values["dismissals"]
        win_team_runs += team_runs
        if match["win_by_wickets"] > 0:
            chase_runs += match_values["runs"]
            chase_balls += match_values["balls"]
            chase_dismissals += match_values["dismissals"]
            chase_team_runs += team_runs
    strike_rate = safe_div(values["runs"], values["balls"]) * 100
    average = safe_div(values["runs"], values["dismissals"])
    win_share = pct(win_runs, win_team_runs)
    chase_share = pct(chase_runs, chase_team_runs)
    chase_sr = safe_div(chase_runs, chase_balls) * 100
    chase_average = safe_div(chase_runs, chase_dismissals)
    return {
        "player": name,
        "runs": values["runs"],
        "balls": values["balls"],
        "strike_rate": strike_rate,
        "average": average,
        "fours": values["fours"],
        "sixes": values["sixes"],
        "matches": len(values["matches"]),
        "seasons": len(values["seasons"]),
        "win_runs": win_runs,
        "win_share": win_share,
        "win_contribution_rating": batter_win_contribution_rating(
            win_runs, values["runs"], win_share, strike_rate, average
        ),
        "chase_runs": chase_runs,
        "chase_strike_rate": chase_sr,
        "chase_average": chase_average,
        "chase_share": chase_share,
        "chase_rating": batter_chase_rating(chase_runs, chase_sr, chase_average, chase_share),
    }


def build_bowler_row(name: str, values: dict, bowler_match: dict, match_meta: dict) -> dict:
    win_balls = win_runs = win_wickets = defense_balls = defense_runs = defense_wickets = 0
    for (player, match_id, bowling_team), match_values in bowler_match.items():
        if player != name:
            continue
        match = match_meta[match_id]
        if match["winner"] != bowling_team:
            continue
        win_balls += match_values["balls"]
        win_runs += match_values["runs"]
        win_wickets += match_values["wickets"]
        if match["win_by_runs"] > 0:
            defense_balls += match_values["balls"]
            defense_runs += match_values["runs"]
            defense_wickets += match_values["wickets"]
    economy = safe_div(values["runs"], values["balls"]) * 6
    strike_rate = safe_div(values["balls"], values["wickets"])
    win_economy = safe_div(win_runs, win_balls) * 6
    defense_economy = safe_div(defense_runs, defense_balls) * 6
    defense_strike_rate = safe_div(defense_balls, defense_wickets)
    return {
        "player": name,
        "wickets": values["wickets"],
        "balls": values["balls"],
        "overs": values["balls"] / 6,
        "runs": values["runs"],
        "economy": economy,
        "strike_rate": strike_rate,
        "matches": len(values["matches"]),
        "seasons": len(values["seasons"]),
        "win_wickets": win_wickets,
        "win_economy": win_economy,
        "win_contribution_rating": bowler_win_contribution_rating(
            win_wickets, win_economy, win_balls, values["wickets"]
        ),
        "defense_balls": defense_balls,
        "defense_wickets": defense_wickets,
        "defense_economy": defense_economy,
        "defense_strike_rate": defense_strike_rate,
        "defense_rating": bowler_defense_rating(defense_wickets, defense_economy, defense_balls),
    }
