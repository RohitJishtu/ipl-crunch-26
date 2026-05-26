"""Single-pass CSV aggregation for IPL Crunch analysis."""

from __future__ import annotations

import csv
from collections import Counter, defaultdict

from .metrics import is_wicket_credited, pct, phase_for_over, safe_div, to_int
from .paths import DATA_PATH
from .ratings import build_batter_row, build_bowler_row, mvp_rating
from .teams import TeamRegistry, build_team_normalization_report
from .venues import VenueRegistry, build_venue_normalization_report


def analyze() -> dict:
    venue_registry = VenueRegistry.from_csv(DATA_PATH)
    team_registry = TeamRegistry.from_csv(DATA_PATH)
    player_teams_in_match: dict[tuple[str, str], str] = {}
    match_meta: dict[str, dict] = {}
    match_teams: dict[str, set[str]] = defaultdict(set)
    phase_team = defaultdict(lambda: {"runs": 0, "legal_balls": 0, "wickets": 0})
    batter = defaultdict(lambda: {"runs": 0, "balls": 0, "fours": 0, "sixes": 0, "dismissals": 0, "matches": set(), "seasons": set()})
    bowler = defaultdict(lambda: {"balls": 0, "runs": 0, "wickets": 0, "matches": set(), "seasons": set()})
    team_innings = defaultdict(lambda: {"runs": 0, "legal_balls": 0, "wickets": 0})
    batter_match = defaultdict(lambda: {"runs": 0, "balls": 0, "fours": 0, "sixes": 0, "dismissals": 0})
    bowler_match = defaultdict(lambda: {"balls": 0, "runs": 0, "wickets": 0})
    row_count = 0

    with DATA_PATH.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        for row in reader:
            row_count += 1
            match_id = row["match_id"]
            season = row["season"]
            team1 = team_registry.normalize(row["team1"])
            team2 = team_registry.normalize(row["team2"])
            batting_team = team_registry.normalize(row["batting_team"])
            bowling_team = team2 if team1 == batting_team else team1
            winner = team_registry.normalize(row["winner"]) if row["winner"].strip() else ""
            toss_winner = team_registry.normalize(row["toss_winner"])
            over = to_int(row["over"])
            phase = phase_for_over(over)
            wides = to_int(row["extras_wides"])
            no_balls = to_int(row["extras_noballs"])
            byes = to_int(row["extras_byes"])
            legbyes = to_int(row["extras_legbyes"])
            runs_batter = to_int(row["runs_batter"])
            runs_total = to_int(row["runs_total"])
            legal_ball = wides == 0 and no_balls == 0
            wicket_kind = row["wicket_kind"].strip()
            player_out = row["wicket_player_out"].strip()

            if match_id not in match_meta:
                venue_raw = row["venue"].strip()
                city = row["city"].strip()
                match_meta[match_id] = {
                    "match_id": match_id,
                    "date": row["date"],
                    "season": season,
                    "venue": venue_registry.normalize(venue_raw, city),
                    "venue_raw": venue_raw,
                    "city": city,
                    "team1": team1,
                    "team2": team2,
                    "toss_winner": toss_winner,
                    "toss_decision": row["toss_decision"],
                    "winner": winner,
                    "win_by_runs": to_int(row["win_by_runs"]),
                    "win_by_wickets": to_int(row["win_by_wickets"]),
                    "player_of_match": row["player_of_match"],
                }
            match_teams[match_id].update([team1, team2])

            phase_key = (match_id, batting_team, phase)
            phase_team[phase_key]["runs"] += runs_total
            phase_team[phase_key]["legal_balls"] += int(legal_ball)
            phase_team[phase_key]["wickets"] += int(bool(wicket_kind))
            team_innings[(match_id, batting_team)]["runs"] += runs_total
            team_innings[(match_id, batting_team)]["legal_balls"] += int(legal_ball)
            team_innings[(match_id, batting_team)]["wickets"] += int(bool(wicket_kind))

            b = batter[row["batter"]]
            b["runs"] += runs_batter
            b["balls"] += int(legal_ball)
            b["fours"] += int(runs_batter == 4)
            b["sixes"] += int(runs_batter == 6)
            b["matches"].add(match_id)
            b["seasons"].add(season)
            player_teams_in_match[(row["batter"], match_id)] = batting_team
            bm = batter_match[(row["batter"], match_id, batting_team)]
            bm["runs"] += runs_batter
            bm["balls"] += int(legal_ball)
            bm["fours"] += int(runs_batter == 4)
            bm["sixes"] += int(runs_batter == 6)
            if player_out == row["batter"] and wicket_kind not in {"", "retired hurt"}:
                b["dismissals"] += 1
                bm["dismissals"] += 1

            bowl = bowler[row["bowler"]]
            bowl["balls"] += int(legal_ball)
            bowl["runs"] += runs_batter + wides + no_balls
            bowl["wickets"] += int(is_wicket_credited(wicket_kind))
            bowl["matches"].add(match_id)
            bowl["seasons"].add(season)
            player_teams_in_match[(row["bowler"], match_id)] = bowling_team
            bowm = bowler_match[(row["bowler"], match_id, bowling_team)]
            bowm["balls"] += int(legal_ball)
            bowm["runs"] += runs_batter + wides + no_balls
            bowm["wickets"] += int(is_wicket_credited(wicket_kind))

    matches = list(match_meta.values())
    decided_matches = [m for m in matches if m["winner"]]
    toss_wins = sum(1 for m in decided_matches if m["toss_winner"] == m["winner"])
    decision_counter = Counter(m["toss_decision"] for m in decided_matches)
    decision_wins = Counter(m["toss_decision"] for m in decided_matches if m["toss_winner"] == m["winner"])
    chase_wins = sum(1 for m in decided_matches if m["win_by_wickets"] > 0)
    bat_first_wins = sum(1 for m in decided_matches if m["win_by_runs"] > 0)

    phase_summary = {}
    for phase in ["Powerplay", "Middle Overs", "Death Overs"]:
        win_runs = win_balls = win_wkts = lose_runs = lose_balls = lose_wkts = 0
        for (match_id, batting_team, p), values in phase_team.items():
            if p != phase:
                continue
            winner = match_meta[match_id]["winner"]
            if batting_team == winner:
                win_runs += values["runs"]
                win_balls += values["legal_balls"]
                win_wkts += values["wickets"]
            else:
                lose_runs += values["runs"]
                lose_balls += values["legal_balls"]
                lose_wkts += values["wickets"]
        winner_rr = safe_div(win_runs, win_balls) * 6
        loser_rr = safe_div(lose_runs, lose_balls) * 6
        phase_summary[phase] = {
            "winner_runs": win_runs,
            "loser_runs": lose_runs,
            "winner_run_rate": winner_rr,
            "loser_run_rate": loser_rr,
            "run_rate_gap": winner_rr - loser_rr,
            "winner_wickets_per_innings": safe_div(win_wkts, len(decided_matches)),
            "loser_wickets_per_innings": safe_div(lose_wkts, len(decided_matches)),
        }

    batter_rows = []
    for name, values in batter.items():
        if values["balls"] < 200:
            continue
        batter_rows.append(build_batter_row(name, values, batter_match, match_meta, team_innings))
    top_batters = sorted(batter_rows, key=lambda r: (r["runs"], r["strike_rate"]), reverse=True)[:25]
    batter_leaderboard = sorted(batter_rows, key=lambda r: (r["win_contribution_rating"], r["chase_rating"]), reverse=True)[:75]
    for rank, row in enumerate(batter_leaderboard, 1):
        row["rank"] = rank

    bowler_rows = []
    for name, values in bowler.items():
        if values["balls"] < 200:
            continue
        bowler_rows.append(build_bowler_row(name, values, bowler_match, match_meta))
    top_bowlers = sorted(bowler_rows, key=lambda r: (r["wickets"], -r["economy"]), reverse=True)[:25]
    bowler_leaderboard = sorted(bowler_rows, key=lambda r: (r["win_contribution_rating"], r["defense_rating"]), reverse=True)[:75]
    for rank, row in enumerate(bowler_leaderboard, 1):
        row["rank"] = rank

    venue_rows = []
    venue_totals = Counter(m["venue"] for m in decided_matches)
    venue_chase_wins = Counter(m["venue"] for m in decided_matches if m["win_by_wickets"] > 0)
    for venue, total in venue_totals.items():
        if total >= 15:
            venue_rows.append({"venue": venue, "matches": total, "chase_win_rate": pct(venue_chase_wins[venue], total)})
    venue_chase = sorted(venue_rows, key=lambda r: r["chase_win_rate"], reverse=True)[:10]
    for row in venue_chase:
        chase_wins_at_venue = venue_chase_wins[row["venue"]]
        row["chase_wins"] = chase_wins_at_venue
        if row["chase_win_rate"] >= 60:
            row["tag"] = "Strong chasing venue"
        elif row["chase_win_rate"] >= 52:
            row["tag"] = "Slight chase edge"
        elif row["chase_win_rate"] <= 45:
            row["tag"] = "Defending-friendly"
        else:
            row["tag"] = "Balanced venue"

    batter_filter_rows = []
    for (player, match_id, batting_team), values in batter_match.items():
        match = match_meta[match_id]
        if not match["winner"] or values["balls"] == 0:
            continue
        team_runs = team_innings[(match_id, batting_team)]["runs"]
        is_win = match["winner"] == batting_team
        batter_filter_rows.append(
            {
                "match_id": match_id,
                "player": player,
                "team": batting_team,
                "runs": values["runs"],
                "balls": values["balls"],
                "dismissals": values["dismissals"],
                "fours": values["fours"],
                "sixes": values["sixes"],
                "team_runs": team_runs,
                "is_win": is_win,
                "is_chase_win": is_win and match["win_by_wickets"] > 0,
            }
        )

    bowler_filter_rows = []
    for (player, match_id, bowling_team), values in bowler_match.items():
        match = match_meta[match_id]
        if not match["winner"] or values["balls"] == 0:
            continue
        is_win = match["winner"] == bowling_team
        bowler_filter_rows.append(
            {
                "match_id": match_id,
                "player": player,
                "team": bowling_team,
                "balls": values["balls"],
                "runs": values["runs"],
                "wickets": values["wickets"],
                "is_win": is_win,
                "is_defend_win": is_win and match["win_by_runs"] > 0,
            }
        )

    season_rows = []
    seasons = sorted(set(m["season"] for m in decided_matches))
    for season in seasons:
        season_decided = [m for m in decided_matches if m["season"] == season]
        season_rows.append(
            {
                "season": season,
                "matches": len(season_decided),
                "toss_win_rate": pct(sum(1 for m in season_decided if m["toss_winner"] == m["winner"]), len(season_decided)),
                "chase_win_rate": pct(sum(1 for m in season_decided if m["win_by_wickets"] > 0), len(season_decided)),
            }
        )

    chase_master = sorted(
        [r for r in batter_rows if r["chase_runs"] >= 250 and r["chase_rating"] > 0],
        key=lambda r: (r["chase_rating"], r["chase_runs"]),
        reverse=True,
    )[:15]
    defense_master = sorted(
        [r for r in bowler_rows if r["defense_balls"] >= 120 and r["defense_rating"] > 0],
        key=lambda r: (r["defense_rating"], r["defense_wickets"]),
        reverse=True,
    )[:15]

    # Team batting baseline for win-driver classification.
    team_rr_totals = defaultdict(lambda: {"runs": 0, "balls": 0})
    for (match_id, batting_team), innings in team_innings.items():
        team_rr_totals[batting_team]["runs"] += innings["runs"]
        team_rr_totals[batting_team]["balls"] += innings["legal_balls"]
    team_avg_rr = {team: safe_div(v["runs"], v["balls"]) * 6 for team, v in team_rr_totals.items()}

    win_driver_counter = Counter()
    win_driver_rows = []
    for match in decided_matches:
        winner = match["winner"]
        loser = match["team1"] if winner == match["team2"] else match["team2"]
        win_rr = safe_div(team_innings[(match["match_id"], winner)]["runs"], team_innings[(match["match_id"], winner)]["legal_balls"]) * 6
        lose_rr = safe_div(team_innings[(match["match_id"], loser)]["runs"], team_innings[(match["match_id"], loser)]["legal_balls"]) * 6
        batting_lift = win_rr - team_avg_rr.get(winner, win_rr)
        bowling_lift = team_avg_rr.get(loser, lose_rr) - lose_rr
        if batting_lift - bowling_lift >= 0.25:
            driver = "Batting-led"
        elif bowling_lift - batting_lift >= 0.25:
            driver = "Bowling-led"
        else:
            driver = "Balanced"
        win_driver_counter[driver] += 1
        win_driver_rows.append(
            {
                "match_id": match["match_id"],
                "season": match["season"],
                "venue": match["venue"],
                "team1": match["team1"],
                "team2": match["team2"],
                "toss_decision": match["toss_decision"],
                "winner": winner,
                "loser": loser,
                "batting_lift": batting_lift,
                "bowling_lift": bowling_lift,
                "driver": driver,
            }
        )

    # Streak analysis.
    sorted_matches = sorted(decided_matches, key=lambda m: (m["date"], m["match_id"]))
    team_current = defaultdict(int)
    team_best = defaultdict(int)
    for match in sorted_matches:
        winner = match["winner"]
        for team in (match["team1"], match["team2"]):
            if team == winner:
                team_current[team] += 1
                team_best[team] = max(team_best[team], team_current[team])
            else:
                team_current[team] = 0
    team_streaks = sorted(
        [{"team": team, "max_win_streak": streak} for team, streak in team_best.items()],
        key=lambda r: r["max_win_streak"],
        reverse=True,
    )[:12]

    batter_50_counts = Counter()
    batter_match_runs = defaultdict(list)
    for (player, match_id, _team), values in batter_match.items():
        batter_match_runs[player].append((match_meta[match_id]["date"], match_id, values["runs"]))
        if values["runs"] >= 50:
            batter_50_counts[player] += 1
    batter_50_streak = []
    for player, entries in batter_match_runs.items():
        longest = current = 0
        for _date, _mid, runs in sorted(entries):
            if runs >= 50:
                current += 1
                longest = max(longest, current)
            else:
                current = 0
        if longest > 0:
            batter_50_streak.append({"player": player, "max_consecutive_50s": longest, "fifties": batter_50_counts[player]})
    batter_50_streak = sorted(batter_50_streak, key=lambda r: (r["max_consecutive_50s"], r["fifties"]), reverse=True)[:12]

    bowler_match_metrics = defaultdict(list)
    for (player, match_id, _team), values in bowler_match.items():
        eco = safe_div(values["runs"], values["balls"]) * 6
        bowler_match_metrics[player].append((match_meta[match_id]["date"], match_id, eco, values["wickets"]))
    bowler_spell_streak = []
    for player, entries in bowler_match_metrics.items():
        entries_sorted = sorted(entries)
        current_eco = current_w2 = 0
        best_eco = best_w2 = 0
        for _date, _mid, eco, wkts in entries_sorted:
            if eco < 6:
                current_eco += 1
                best_eco = max(best_eco, current_eco)
            else:
                current_eco = 0
            if wkts >= 2:
                current_w2 += 1
                best_w2 = max(best_w2, current_w2)
            else:
                current_w2 = 0
        if best_eco > 0 or best_w2 > 0:
            bowler_spell_streak.append({"player": player, "max_consecutive_sub6_eco": best_eco, "max_consecutive_2w": best_w2})
    bowler_spell_streak = sorted(bowler_spell_streak, key=lambda r: (r["max_consecutive_2w"], r["max_consecutive_sub6_eco"]), reverse=True)[:12]

    mom_filter_rows = []
    for match in decided_matches:
        player = match["player_of_match"].strip()
        if not player:
            continue
        team = player_teams_in_match.get((player, match["match_id"]), "")
        mom_filter_rows.append(
            {
                "match_id": match["match_id"],
                "player": player,
                "team": team,
                "season": match["season"],
                "won_match": bool(team and match["winner"] == team),
            }
        )

    mvp_stats = defaultdict(lambda: {"mom_awards": 0, "mom_in_wins": 0, "teams": set()})
    for row in mom_filter_rows:
        stats = mvp_stats[row["player"]]
        stats["mom_awards"] += 1
        if row["won_match"]:
            stats["mom_in_wins"] += 1
        if row["team"]:
            stats["teams"].add(row["team"])

    mvp_rows = []
    for player, stats in mvp_stats.items():
        mom_win_rate = pct(stats["mom_in_wins"], stats["mom_awards"])
        mvp_rows.append(
            {
                "player": player,
                "mom_awards": stats["mom_awards"],
                "mom_in_wins": stats["mom_in_wins"],
                "mom_win_rate": mom_win_rate,
                "mvp_rating": mvp_rating(stats["mom_awards"], stats["mom_in_wins"], mom_win_rate),
                "teams": len(stats["teams"]),
            }
        )
    mvp_leaderboard = sorted(mvp_rows, key=lambda r: (r["mvp_rating"], r["mom_awards"]), reverse=True)[:75]
    for rank, row in enumerate(mvp_leaderboard, 1):
        row["rank"] = rank

    raw_venues = {m.get("venue_raw", m["venue"]) for m in matches}
    city_by_venue = {m.get("venue_raw", m["venue"]): m["city"] for m in matches}
    venue_normalization = build_venue_normalization_report(raw_venues, city_by_venue, venue_registry)
    team_normalization = build_team_normalization_report(team_registry)

    phase_impact = max(phase_summary.items(), key=lambda item: abs(item[1]["run_rate_gap"]))
    surprise = (
        f"The toss itself is almost neutral at {pct(toss_wins, len(decided_matches)):.1f}%, "
        f"but the decision after winning it matters: field-first toss winners won "
        f"{pct(decision_wins['field'], decision_counter['field']):.1f}% versus "
        f"{pct(decision_wins['bat'], decision_counter['bat']):.1f}% for bat-first toss winners. "
        f"Separately, {phase_impact[0]} has the biggest winner-loser run-rate gap "
        f"({phase_impact[1]['run_rate_gap']:.2f} RPO)."
    )

    return {
        "columns": columns,
        "row_count": row_count,
        "match_count": len(matches),
        "season_count": len(seasons),
        "seasons": seasons,
        "teams": sorted({team for teams in match_teams.values() for team in teams}),
        "venues": sorted({m["venue"] for m in decided_matches}),
        "venue_normalization": {
            "raw_venue_count": len(raw_venues),
            "canonical_venue_count": len({m["venue"] for m in decided_matches}),
            "mappings": venue_normalization,
        },
        "team_normalization": {
            "raw_team_count": len(team_registry._raw_to_canonical),
            "canonical_team_count": len(set(team_registry._raw_to_canonical.values())),
            "mappings": team_normalization,
        },
        "mom_filter_rows": mom_filter_rows,
        "mvp_leaderboard": mvp_leaderboard,
        "filter_matches": [
            {
                "match_id": m["match_id"],
                "season": m["season"],
                "venue": m["venue"],
                "city": m["city"],
                "team1": m["team1"],
                "team2": m["team2"],
                "winner": m["winner"],
                "toss_winner": m["toss_winner"],
                "toss_decision": m["toss_decision"],
                "date": m["date"],
                "win_mode": "Chase" if m["win_by_wickets"] > 0 else "Defend" if m["win_by_runs"] > 0 else "Other",
                "player_of_match": m["player_of_match"].strip(),
            }
            for m in decided_matches
        ],
        "batter_filter_rows": batter_filter_rows,
        "bowler_filter_rows": bowler_filter_rows,
        "toss": {
            "wins": toss_wins,
            "matches": len(decided_matches),
            "win_rate": pct(toss_wins, len(decided_matches)),
            "decision_counter": dict(decision_counter),
            "decision_wins": dict(decision_wins),
            "decision_rates": {k: pct(decision_wins[k], decision_counter[k]) for k in decision_counter},
        },
        "win_mode": {
            "chase_wins": chase_wins,
            "bat_first_wins": bat_first_wins,
            "chase_win_rate": pct(chase_wins, len(decided_matches)),
            "bat_first_win_rate": pct(bat_first_wins, len(decided_matches)),
        },
        "phase_summary": phase_summary,
        "top_batters": top_batters,
        "batter_leaderboard": batter_leaderboard,
        "top_bowlers": top_bowlers,
        "bowler_leaderboard": bowler_leaderboard,
        "venue_chase": venue_chase,
        "season_rows": season_rows,
        "chase_master": chase_master,
        "defense_master": defense_master,
        "win_driver": {
            "shares": {k: pct(v, len(decided_matches)) for k, v in win_driver_counter.items()},
            "rows": win_driver_rows,
            "sample_rows": win_driver_rows[:40],
        },
        "streaks": {
            "team_win_streaks": team_streaks,
            "batter_50_streaks": batter_50_streak,
            "bowler_spell_streaks": bowler_spell_streak,
        },
        "surprise": surprise,
    }
