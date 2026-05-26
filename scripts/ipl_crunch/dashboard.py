"""Generate the static IPL Crunch dashboard HTML."""

from __future__ import annotations

import html
import json

from .charts import svg_grouped_bar_chart, svg_line_chart
from .paths import DASHBOARD_DIR
from .tables import html_table


def _streak_cards_html(
    rows: list[dict],
    name_key: str,
    value_key: str,
    value_label: str,
    detail_key: str | None = None,
    detail_template: str | None = None,
    limit: int = 10,
) -> str:
    if not rows:
        return '<p class="streak-empty">No data for this slice.</p>'
    parts = ['<div class="streak-rank-list">']
    for rank, row in enumerate(rows[:limit], 1):
        name = html.escape(str(row[name_key]))
        value = row[value_key]
        value_text = f"{value:,}" if isinstance(value, int) else f"{value:.0f}" if isinstance(value, float) else str(value)
        detail = ""
        if detail_key and detail_template:
            detail = f'<span class="streak-detail">{html.escape(detail_template.format(**row))}</span>'
        rank_label = {1: "1", 2: "2", 3: "3"}.get(rank, str(rank))
        parts.append(
            f'<div class="streak-card rank-{rank}">'
            f'<div class="streak-rank">{rank_label}</div>'
            f'<div class="streak-body"><strong>{name}</strong>{detail}</div>'
            f'<div class="streak-value"><span>{html.escape(value_label)}</span><b>{value_text}</b></div>'
            f"</div>"
        )
    parts.append("</div>")
    return "".join(parts)


def _phase_game_cards_html(phase_summary: dict) -> str:
    annotations = {
        "Powerplay": (
            "Overs 1–6",
            "Measures how much faster winners score than losers early. "
            "A 1.0 RPO gap means winners score about 6 extra runs per 6-ball over in this phase.",
        ),
        "Middle Overs": (
            "Overs 7–15",
            "Shows control between the powerplay and death. "
            "Winners keep scoring while limiting wicket loss in the middle.",
        ),
        "Death Overs": (
            "Overs 16–20",
            "The finish — highest gaps here mean matches are decided in the closing overs, not the start.",
        ),
    }
    top_phase = max(phase_summary.items(), key=lambda item: item[1]["run_rate_gap"])[0]
    cards = []
    for phase, values in phase_summary.items():
        overs, insight = annotations[phase]
        top_class = " is-leader" if phase == top_phase else ""
        badge = '<b class="phase-badge">Widest gap</b>' if phase == top_phase else ""
        cards.append(
            f'<article class="phase-game-card{top_class}">'
            f'<div class="phase-game-head"><div><span>{html.escape(phase)}</span>'
            f"<em>{overs}</em></div>{badge}</div>"
            f'<div class="phase-gap"><span>Run-rate gap</span><strong>{values["run_rate_gap"]:.2f} RPO</strong>'
            f"<small>Winner RR {values['winner_run_rate']:.2f} vs loser RR {values['loser_run_rate']:.2f}</small></div>"
            f'<div class="phase-game-metrics">'
            f'<div><span>Winner wkts/inn</span><b>{values["winner_wickets_per_innings"]:.2f}</b></div>'
            f'<div><span>Loser wkts/inn</span><b>{values["loser_wickets_per_innings"]:.2f}</b></div>'
            f"</div>"
            f'<p class="phase-game-insight">{html.escape(insight)}</p>'
            f"</article>"
        )
    return "".join(cards)


def write_dashboard(results: dict) -> None:
    DASHBOARD_DIR.mkdir(exist_ok=True)
    phase_labels = list(results["phase_summary"].keys())
    winner_rr = [results["phase_summary"][p]["winner_run_rate"] for p in phase_labels]
    loser_rr = [results["phase_summary"][p]["loser_run_rate"] for p in phase_labels]
    season_labels = [r["season"] for r in results["season_rows"]]
    season_chase = [r["chase_win_rate"] for r in results["season_rows"]]
    season_toss = [r["toss_win_rate"] for r in results["season_rows"]]
    season_gaps = [c - t for c, t in zip(season_chase, season_toss)]
    avg_chase_rate = sum(season_chase) / len(season_chase) if season_chase else 0.0
    avg_toss_rate = sum(season_toss) / len(season_toss) if season_toss else 0.0
    avg_gap = sum(season_gaps) / len(season_gaps) if season_gaps else 0.0
    chase_above_toss_count = sum(1 for gap in season_gaps if gap > 0)
    stronger_factor = "chasing conditions" if avg_gap >= 0 else "toss advantage"
    chase_start = season_chase[0] if season_chase else 0.0
    chase_end = season_chase[-1] if season_chase else 0.0
    chase_trend = (
        "improved over time"
        if chase_end - chase_start >= 2.0
        else "declined over time"
        if chase_start - chase_end >= 2.0
        else "remained broadly stable"
    )
    field_rate = results["toss"]["decision_rates"].get("field", 0)
    bat_rate = results["toss"]["decision_rates"].get("bat", 0)
    toss_overall = results["toss"]["win_rate"]
    phase_game_cards = _phase_game_cards_html(results["phase_summary"])
    batter_streak_cards = _streak_cards_html(
        results["streaks"]["batter_50_streaks"],
        "player",
        "max_consecutive_50s",
        "Best streak",
        detail_key="fifties",
        detail_template="{fifties} total 50+ scores",
    )
    bowler_streak_cards = _streak_cards_html(
        results["streaks"]["bowler_spell_streaks"],
        "player",
        "max_consecutive_2w",
        "2+ wkt streak",
        detail_key="max_consecutive_sub6_eco",
        detail_template="{max_consecutive_sub6_eco} matches under 6 economy",
    )
    team_streak_cards = _streak_cards_html(
        results["streaks"]["team_win_streaks"],
        "team",
        "max_win_streak",
        "Win streak",
    )
    phase_cards = "\n".join(
        f"""<article class="phase-card">
          <span>{html.escape(phase)}</span>
          <strong>{values["run_rate_gap"]:.2f} RPO</strong>
          <small>Winner RR {values["winner_run_rate"]:.2f} vs loser RR {values["loser_run_rate"]:.2f}</small>
        </article>"""
        for phase, values in results["phase_summary"].items()
    )
    top_batter = results["batter_leaderboard"][0]
    top_bowler = results["bowler_leaderboard"][0]
    top_mvp = results["mvp_leaderboard"][0] if results["mvp_leaderboard"] else None
    team_options = "\n".join(f'<option value="{html.escape(team)}">{html.escape(team)}</option>' for team in results["teams"])
    venue_options = "\n".join(f'<option value="{html.escape(venue)}">{html.escape(venue)}</option>' for venue in results["venues"])
    season_options = "\n".join(f'<option value="{html.escape(season)}">{html.escape(season)}</option>' for season in results["seasons"])
    dashboard_json = json.dumps(
        {
            "matches": results["filter_matches"],
            "winDrivers": results["win_driver"]["rows"],
            "batterMatches": results["batter_filter_rows"],
            "bowlerMatches": results["bowler_filter_rows"],
            "momMatches": results["mom_filter_rows"],
        }
    ).replace("</", "<\\/")

    dashboard = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>IPL Crunch '26 Dashboard</title>
  <style>
    :root {{
      --ink: #0f1c2e;
      --muted: #627184;
      --line: #d8e0e8;
      --panel: #ffffff;
      --bg: #eef3f9;
      --wash: #edf4fb;
      --blue: #2d5f8f;
      --blue-2: #6f90ad;
      --teal: #2e7774;
      --amber: #bd7b39;
      --red: #9a4742;
      --shadow: 0 14px 32px rgba(31, 55, 82, 0.08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      color: var(--ink);
      background: var(--bg);
    }}
    header {{
      padding: 22px clamp(18px, 4vw, 54px) 16px;
      border-bottom: 1px solid var(--line);
      background: linear-gradient(180deg, #ffffff 0%, #e8f0fa 100%);
      box-shadow: 0 1px 0 rgba(45, 95, 143, 0.06);
    }}
    .eyebrow {{ margin: 0 0 6px; color: var(--blue); font-size: 12px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; }}
    h1 {{ margin: 0 0 8px; max-width: 920px; font-size: clamp(26px, 3.2vw, 42px); line-height: 1.04; letter-spacing: 0; }}
    h2 {{ margin: 0 0 14px; font-size: 20px; }}
    h3 {{ margin: 0 0 7px; font-size: 15px; }}
    p {{ margin: 0; color: var(--muted); line-height: 1.5; }}
    main {{ padding: 18px clamp(18px, 4vw, 54px) 42px; }}
    .hero-meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 14px;
    }}
    .pill {{
      border: 1px solid var(--line);
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.64);
      color: var(--muted);
      padding: 8px 12px;
      font-size: 13px;
      font-weight: 650;
    }}
    .creative-strip {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
      margin-bottom: 18px;
    }}
    .creative-card {{
      background: linear-gradient(135deg, #ffffff 0%, #f2f8ff 55%, #ecf7f4 100%);
      border: 1px solid var(--line);
      border-radius: 10px;
      box-shadow: var(--shadow);
      padding: 16px;
      min-height: 150px;
    }}
    .creative-card h3 {{
      margin: 0 0 10px;
      font-size: 16px;
    }}
    .creative-card p {{
      color: var(--muted);
      font-size: 13px;
      margin-bottom: 12px;
    }}
    .dial-wrap {{
      display: flex;
      gap: 14px;
      align-items: center;
    }}
    .dial {{
      --chase: 50;
      width: 110px;
      height: 110px;
      border-radius: 50%;
      background: conic-gradient(var(--teal) calc(var(--chase) * 1%), #f1c89e 0);
      position: relative;
      flex-shrink: 0;
    }}
    .dial::after {{
      content: "";
      position: absolute;
      inset: 12px;
      border-radius: 50%;
      background: #fff;
      border: 1px solid var(--line);
    }}
    .dial-value {{
      position: absolute;
      inset: 0;
      display: grid;
      place-items: center;
      font-size: 18px;
      font-weight: 800;
      color: var(--ink);
      z-index: 1;
    }}
    .dial-legend {{
      display: grid;
      gap: 6px;
      font-size: 12px;
      color: var(--muted);
    }}
    .legend-dot {{
      display: inline-block;
      width: 10px;
      height: 10px;
      border-radius: 999px;
      margin-right: 6px;
      vertical-align: middle;
    }}
    .legend-dot.chase {{ background: var(--teal); }}
    .legend-dot.defend {{ background: #f1c89e; }}
    .storyline-box {{
      border-left: 4px solid var(--blue);
      background: rgba(255, 255, 255, 0.72);
      padding: 12px 14px;
      border-radius: 8px;
      min-height: 94px;
      font-size: 13px;
      color: var(--ink);
      line-height: 1.45;
    }}
    .filters {{
      display: grid;
      grid-template-columns: repeat(6, minmax(130px, 1fr));
      gap: 10px;
      margin-bottom: 16px;
      padding: 14px;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
    }}
    label {{ display: grid; gap: 6px; color: var(--muted); font-size: 11px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.04em; }}
    select {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 6px;
      background: #fbfdff;
      color: var(--ink);
      padding: 9px 10px;
      font: inherit;
      min-height: 39px;
    }}
    .kpis {{
      display: grid;
      grid-template-columns: repeat(5, minmax(140px, 1fr));
      gap: 14px;
      margin-bottom: 18px;
    }}
    .kpi, section {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
    }}
    .kpi {{ padding: 16px 16px 18px; min-height: 118px; position: relative; overflow: hidden; transition: transform 0.15s ease, box-shadow 0.15s ease; }}
    .kpi:hover {{ transform: translateY(-2px); box-shadow: 0 18px 36px rgba(31, 55, 82, 0.12); }}
    .kpi:after {{ content: ""; position: absolute; inset: auto 14px 12px 14px; height: 3px; background: var(--blue); border-radius: 2px; opacity: 0.45; }}
    .kpi:nth-child(2):after {{ background: var(--teal); }}
    .kpi:nth-child(3):after {{ background: var(--blue); }}
    .kpi:nth-child(4):after {{ background: var(--red); }}
    .kpi:nth-child(5):after {{ background: var(--amber); }}
    .kpi span {{ display: block; color: var(--muted); font-size: 12px; font-weight: 700; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi strong {{ display: block; font-size: clamp(25px, 3vw, 34px); line-height: 1; }}
    .kpi small {{ display: block; color: var(--muted); margin-top: 9px; font-size: 12px; }}
    .story {{
      display: grid;
      grid-template-columns: 1.1fr 0.9fr;
      gap: 18px;
      margin-bottom: 18px;
    }}
    .insight {{
      border-left: 4px solid var(--blue);
      padding: 18px 18px 18px 20px;
      background: #f7fbff;
      color: var(--ink);
      border-radius: 8px;
      border-top: 1px solid var(--line);
      border-right: 1px solid var(--line);
      border-bottom: 1px solid var(--line);
    }}
    .question-stack {{
      display: grid;
      gap: 10px;
    }}
    .question {{
      padding: 14px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: rgba(255, 255, 255, 0.68);
    }}
    .question b {{ display: block; font-size: 14px; }}
    .question span {{ color: var(--muted); font-size: 12px; }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(280px, 1fr));
      gap: 18px;
    }}
    section {{ padding: 18px; overflow: hidden; }}
    .chart-section {{ min-height: 0; padding: 14px 16px; }}
    .chart-section.subtle {{
      background: #f8fafc;
      border: 1px solid #e8edf2;
      box-shadow: none;
    }}
    .chart-wrap {{
      max-width: 640px;
      margin: 0 auto;
      padding: 6px 4px 2px;
      border-radius: 8px;
      background: rgba(255, 255, 255, 0.55);
    }}
    .chart-wrap svg {{
      width: 100%;
      height: auto;
      max-height: 210px;
      display: block;
    }}
    .phase-strip {{
      display: grid;
      grid-template-columns: repeat(3, minmax(120px, 1fr));
      gap: 8px;
      margin-top: 10px;
      max-width: 640px;
      margin-left: auto;
      margin-right: auto;
    }}
    .phase-card {{
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: rgba(255, 255, 255, 0.7);
    }}
    .phase-card span, .split-card span {{ display: block; color: var(--muted); font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; }}
    .phase-card strong, .split-card strong {{ display: block; margin: 5px 0 3px; font-size: 18px; font-weight: 700; color: var(--ink); }}
    .phase-card small, .split-card small {{ color: var(--muted); font-size: 11px; line-height: 1.35; }}
    .split {{
      display: grid;
      grid-template-columns: repeat(2, minmax(140px, 1fr));
      gap: 12px;
      margin-bottom: 12px;
    }}
    .split.compact {{ gap: 10px; margin-bottom: 8px; }}
    .split-card {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
      background: #fbfcfb;
    }}
    .split-card.compact {{ padding: 10px; }}
    .split-card.field {{ border-top: 4px solid var(--blue); }}
    .split-card.bat {{ border-top: 4px solid var(--amber); }}
    svg {{ width: 100%; height: auto; display: block; }}
    .chart-title {{ font-size: 12px; font-weight: 650; fill: #7a8796; }}
    .axis-label, .x-label, .legend {{ font-size: 10px; fill: #9aa5b1; }}
    .x-label {{ text-anchor: middle; }}
    .value-label {{ font-size: 10px; fill: var(--muted); }}
    .gridline {{ stroke: #eef1f4; stroke-width: 1; }}
    .refline {{ stroke: #c8d0d8; stroke-dasharray: 3 4; stroke-width: 1; opacity: 0.85; }}
    .line-a, .line-b {{ fill: none; stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; opacity: 0.9; }}
    .line-a {{ stroke: #8aa3b8; }}
    .line-b {{ stroke: #c4a882; }}
    .dot-a {{ fill: #8aa3b8; opacity: 0.85; }}
    .dot-b {{ fill: #c4a882; opacity: 0.85; }}
    .table-grid {{ display: grid; grid-template-columns: repeat(2, minmax(280px, 1fr)); gap: 16px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ padding: 10px 8px; border-bottom: 1px solid var(--line); text-align: left; white-space: nowrap; }}
    th {{ color: var(--muted); font-weight: 800; font-size: 12px; text-transform: uppercase; letter-spacing: 0.03em; }}
    tbody tr:hover {{ background: #f5f9fd; }}
    .leaderboards {{ margin-bottom: 18px; }}
    .leaderboard-head {{ display: flex; align-items: end; justify-content: space-between; gap: 14px; margin-bottom: 12px; }}
    .leaderboard-head p {{ max-width: 650px; }}
    .show-more {{
      border: 1px solid var(--line);
      background: #f8fbff;
      color: var(--blue);
      border-radius: 6px;
      padding: 9px 12px;
      font-weight: 800;
      cursor: pointer;
    }}
    .show-more:hover {{ background: #edf4fb; }}
    .wide {{ grid-column: 1 / -1; }}
    .metric-note {{
      padding: 12px;
      margin-bottom: 12px;
      background: #f7fbff;
      border: 1px solid var(--line);
      border-radius: 8px;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.45;
    }}
    .conclusion-panel {{
      margin-top: 12px;
      padding: 12px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #f8fbff;
      color: var(--ink);
      line-height: 1.45;
      font-size: 13px;
    }}
    .conclusion-panel b {{
      display: inline-block;
      margin-bottom: 4px;
    }}
    .venue-list {{
      display: grid;
      gap: 10px;
    }}
    .venue-row {{
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 12px;
      align-items: center;
      padding: 10px 0;
      border-bottom: 1px solid var(--line);
    }}
    .venue-row:last-child {{ border-bottom: 0; }}
    .venue-row b {{ font-size: 13px; }}
    .venue-row span {{ color: var(--muted); font-size: 12px; }}
    footer {{ padding: 0 clamp(18px, 4vw, 58px) 34px; color: var(--muted); font-size: 12px; }}
    .tab-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 18px;
      padding: 6px;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 10px;
      box-shadow: var(--shadow);
    }}
    .tab-btn {{
      flex: 1;
      min-width: 140px;
      border: 1px solid transparent;
      border-radius: 8px;
      background: transparent;
      color: var(--muted);
      padding: 12px 16px;
      font: inherit;
      font-size: 14px;
      font-weight: 750;
      cursor: pointer;
      transition: background 0.15s, color 0.15s, border-color 0.15s, box-shadow 0.15s;
    }}
    .tab-btn:hover {{
      background: var(--wash);
      color: var(--ink);
    }}
    .tab-btn.active {{
      background: linear-gradient(180deg, #ffffff 0%, #e8f0fa 100%);
      box-shadow: 0 1px 0 rgba(45, 95, 143, 0.06);
      border-color: var(--line);
      color: var(--blue);
      box-shadow: 0 4px 12px rgba(45, 95, 143, 0.12);
    }}
    .tab-btn span {{
      display: block;
      font-size: 11px;
      font-weight: 600;
      color: var(--muted);
      margin-top: 3px;
      text-transform: none;
      letter-spacing: 0;
    }}
    .tab-btn.active span {{ color: var(--blue-2); }}
    .tab-panel {{ display: none; animation: tabFade 0.22s ease; }}
    .tab-panel.active {{ display: block; }}
    @keyframes tabFade {{
      from {{ opacity: 0; transform: translateY(4px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}
    .tab-intro {{
      margin: 0 0 16px;
      padding: 12px 14px;
      border-radius: 8px;
      border: 1px solid var(--line);
      background: linear-gradient(90deg, #f7fbff 0%, #f3faf8 100%);
      color: var(--muted);
      font-size: 13px;
      line-height: 1.45;
    }}
    .toss-strip {{
      padding: 16px 18px;
      margin-bottom: 0;
    }}
    .toss-strip h2 {{ margin-bottom: 10px; }}
    .toss-grid {{
      display: grid;
      grid-template-columns: repeat(4, minmax(120px, 1fr));
      gap: 10px;
      align-items: stretch;
    }}
    .toss-stat {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px 14px;
      background: #fbfcfe;
      min-height: 0;
    }}
    .toss-stat span {{
      display: block;
      font-size: 11px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
      margin-bottom: 6px;
    }}
    .toss-stat strong {{ display: block; font-size: 28px; line-height: 1; margin-bottom: 4px; }}
    .toss-stat small {{ color: var(--muted); font-size: 11px; line-height: 1.35; }}
    .toss-stat.neutral {{ border-top: 3px solid var(--blue-2); }}
    .toss-stat.field {{ border-top: 3px solid var(--blue); }}
    .toss-stat.bat {{ border-top: 3px solid var(--amber); }}
    .toss-callout {{
      border: 1px dashed #c9d9ea;
      border-radius: 8px;
      padding: 12px 14px;
      background: #f7fbff;
      font-size: 12px;
      line-height: 1.45;
      color: var(--ink);
    }}
    .toss-callout b {{ color: var(--blue); }}
    .phase-game-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(200px, 1fr));
      gap: 12px;
    }}
    .phase-game-card {{
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 14px;
      background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
    }}
    .phase-game-card.is-leader {{
      border-color: #9ec4e8;
      box-shadow: 0 10px 24px rgba(45, 95, 143, 0.1);
    }}
    .phase-game-head {{
      display: flex;
      justify-content: space-between;
      align-items: start;
      gap: 8px;
      margin-bottom: 10px;
    }}
    .phase-game-head span {{
      display: block;
      font-size: 15px;
      font-weight: 800;
      color: var(--ink);
    }}
    .phase-game-head em {{
      display: block;
      font-style: normal;
      font-size: 11px;
      color: var(--muted);
      margin-top: 2px;
    }}
    .phase-badge {{
      font-size: 10px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--blue);
      background: #e8f2fb;
      border-radius: 999px;
      padding: 4px 8px;
      white-space: nowrap;
    }}
    .phase-gap span {{
      display: block;
      font-size: 11px;
      font-weight: 750;
      text-transform: uppercase;
      color: var(--muted);
      letter-spacing: 0.03em;
    }}
    .phase-gap strong {{ display: block; font-size: 26px; margin: 4px 0; }}
    .phase-gap small {{ color: var(--muted); font-size: 11px; }}
    .phase-game-metrics {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin: 10px 0;
    }}
    .phase-game-metrics div {{
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 8px;
      background: rgba(255,255,255,0.8);
    }}
    .phase-game-metrics span {{
      display: block;
      font-size: 10px;
      text-transform: uppercase;
      color: var(--muted);
      font-weight: 700;
    }}
    .phase-game-metrics b {{ font-size: 16px; }}
    .phase-game-insight {{
      margin: 0;
      font-size: 12px;
      line-height: 1.45;
      color: var(--muted);
    }}
    .streak-board {{
      display: grid;
      grid-template-columns: repeat(3, minmax(220px, 1fr));
      gap: 14px;
    }}
    .streak-panel {{
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 14px;
      background: var(--panel);
    }}
    .streak-panel h3 {{
      margin: 0 0 4px;
      font-size: 15px;
    }}
    .streak-panel .panel-note {{
      margin: 0 0 12px;
      font-size: 11px;
      color: var(--muted);
      line-height: 1.4;
    }}
    .streak-rank-list {{ display: grid; gap: 8px; }}
    .streak-card {{
      display: grid;
      grid-template-columns: 34px 1fr auto;
      gap: 10px;
      align-items: center;
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fbfdff;
    }}
    .streak-card.rank-1 {{ border-color: #d4e4f4; background: linear-gradient(90deg, #f3f8ff 0%, #ffffff 100%); }}
    .streak-card.rank-2 {{ border-color: #dde8f2; }}
    .streak-card.rank-3 {{ border-color: #e4ebf2; }}
    .streak-rank {{
      width: 28px;
      height: 28px;
      border-radius: 999px;
      display: grid;
      place-items: center;
      font-size: 12px;
      font-weight: 800;
      color: var(--blue);
      background: #e8f0fa;
    }}
    .streak-body strong {{ display: block; font-size: 13px; }}
    .streak-detail {{ display: block; font-size: 11px; color: var(--muted); margin-top: 2px; }}
    .streak-value {{ text-align: right; }}
    .streak-value span {{
      display: block;
      font-size: 10px;
      text-transform: uppercase;
      color: var(--muted);
      font-weight: 700;
    }}
    .streak-value b {{ font-size: 18px; color: var(--ink); }}
    .streak-empty {{ color: var(--muted); font-size: 12px; margin: 0; }}
    .driver-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(160px, 1fr));
      gap: 12px;
    }}
    .driver-chip {{
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 14px;
      background: #fbfcfe;
      position: relative;
      overflow: hidden;
    }}
    .driver-chip::after {{
      content: "";
      position: absolute;
      left: 0;
      right: 0;
      bottom: 0;
      height: 4px;
    }}
    .driver-chip.batting::after {{ background: var(--teal); }}
    .driver-chip.bowling::after {{ background: var(--blue); }}
    .driver-chip.balanced::after {{ background: var(--amber); }}
    .driver-chip b {{ display: block; font-size: 13px; margin-bottom: 6px; }}
    .driver-chip span {{ display: block; font-size: 11px; color: var(--muted); line-height: 1.35; margin-bottom: 8px; }}
    .driver-chip strong {{ font-size: 30px; line-height: 1; }}
    .metric-summary {{
      font-size: 13px;
      color: var(--muted);
      margin-bottom: 12px;
      line-height: 1.45;
    }}
    .filter-notice {{
      margin: 0 0 14px;
      padding: 10px 12px;
      border-radius: 8px;
      border: 1px solid #c9d9ea;
      background: #eef5fc;
      color: var(--ink);
      font-size: 12px;
      line-height: 1.4;
    }}
    .filter-frozen-wrap {{
      position: relative;
    }}
    .filter-frozen-wrap.is-frozen > .frozen-content {{
      opacity: 0.42;
      pointer-events: none;
      user-select: none;
    }}
    .filter-frozen-wrap.is-frozen .frozen-badge {{
      display: block;
    }}
    .frozen-badge {{
      display: none;
      margin-bottom: 10px;
      padding: 8px 10px;
      border-radius: 6px;
      border: 1px dashed var(--line);
      background: #fff8ef;
      color: #8a5a24;
      font-size: 12px;
      font-weight: 650;
    }}
    label.filter-disabled {{
      opacity: 0.55;
    }}
    label.filter-disabled select {{
      cursor: not-allowed;
      background: #f2f4f7;
    }}
    .lb-tab-bar {{
      display: flex;
      gap: 8px;
      margin-bottom: 14px;
      padding: 4px;
      background: #f0f4f9;
      border-radius: 8px;
      width: fit-content;
    }}
    .lb-tab-btn {{
      border: 1px solid transparent;
      border-radius: 6px;
      background: transparent;
      color: var(--muted);
      padding: 8px 14px;
      font: inherit;
      font-size: 13px;
      font-weight: 750;
      cursor: pointer;
    }}
    .lb-tab-btn:hover {{
      color: var(--ink);
      background: rgba(255, 255, 255, 0.7);
    }}
    .lb-tab-btn.active {{
      background: var(--panel);
      border-color: var(--line);
      color: var(--blue);
      box-shadow: 0 2px 8px rgba(45, 95, 143, 0.1);
    }}
    .lb-panel {{ display: none; }}
    .lb-panel.active {{ display: block; }}
    .rating-method-compact {{
      margin-bottom: 18px;
      padding: 14px 16px;
    }}
    .rating-method-compact h2 {{
      margin-bottom: 8px;
      font-size: 17px;
    }}
    @media (max-width: 980px) {{
      .kpis {{ grid-template-columns: repeat(2, minmax(140px, 1fr)); }}
      .kpis, .grid, .story, .table-grid, .filters, .creative-strip, .mvp-hero, .streak-board, .phase-game-grid, .toss-grid, .driver-grid {{ grid-template-columns: 1fr; }}
      .tab-btn {{ min-width: 100%; }}
      .phase-strip {{ grid-template-columns: 1fr; }}
    }}
    @media (max-width: 560px) {{
      header {{ padding-top: 24px; }}
      .split {{ grid-template-columns: 1fr; }}
      th, td {{ white-space: normal; }}
    }}
  </style>
</head>
<body>
  <header>
    <p class="eyebrow">IPL Crunch '26 / Ball-by-ball analytics</p>
    <h1>IPL Crunch Analysis</h1>
    <p>What actually wins IPL matches: toss choice, chasing, player contribution, or phase control.</p>
    <div class="hero-meta">
      <span class="pill">Source: att_0_1778303821_c3a907.csv</span>
      <span class="pill">Seasons: {results["seasons"][0]} to {results["seasons"][-1]}</span>
      <span class="pill">Phase model: Powerplay / Middle / Death</span>
      <span class="pill">Teams: {results["team_normalization"]["canonical_team_count"]} canonical franchises</span>
    </div>
  </header>
  <main>
    <section class="filters" aria-label="Dashboard filters">
      <label>Season
        <select id="seasonFilter"><option value="All">All seasons</option>{season_options}</select>
      </label>
      <label>Team
        <select id="teamFilter"><option value="All">All teams</option>{team_options}</select>
      </label>
      <label>Venue
        <select id="venueFilter"><option value="All">All venues</option>{venue_options}</select>
      </label>
      <label>Toss decision
        <select id="tossFilter"><option value="All">Bat or field</option><option value="bat">Bat</option><option value="field">Field</option></select>
      </label>
      <label>Result type
        <select id="modeFilter"><option value="All">Chase or defend</option><option value="Chase">Chase win</option><option value="Defend">Defending win</option></select>
      </label>
      <label id="thresholdFilterLabel">Player threshold
        <select id="thresholdFilter"><option value="0">All qualified</option><option value="50">50+ matches</option><option value="100">100+ matches</option><option value="150">150+ matches</option></select>
      </label>
    </section>
    <div id="filterScopeNotice" class="filter-notice" hidden></div>
    <nav class="tab-bar" role="tablist" aria-label="Dashboard sections">
      <button type="button" class="tab-btn active" role="tab" aria-selected="true" data-tab="tab-main" id="tabBtnHome">Home<span>KPIs, ratings &amp; leaderboards</span></button>
      <button type="button" class="tab-btn" role="tab" aria-selected="false" data-tab="tab-insights" id="tabBtnInsights">Insights<span>Trends, venues &amp; specialists</span></button>
      <button type="button" class="tab-btn" role="tab" aria-selected="false" data-tab="tab-mvp" id="tabBtnMvp">MVP<span>Player of the Match</span></button>
      <button type="button" class="tab-btn" role="tab" aria-selected="false" data-tab="tab-streak" id="tabBtnStreak">Streak Analysis<span>Momentum &amp; win drivers</span></button>
    </nav>
    <div id="tab-main" class="tab-panel active" role="tabpanel" aria-labelledby="tabBtnHome">
    <div class="kpis">
      <div class="kpi"><span>Visible matches</span><strong id="filteredMatches">{results["match_count"]:,}</strong><small>Filtered decided matches</small></div>
      <div class="kpi"><span>Chasing win rate</span><strong id="filteredChase">{results["win_mode"]["chase_win_rate"]:.1f}%</strong><small>Updates with filters</small></div>
      <div class="kpi"><span>Best batter rating</span><strong id="filteredBatter">{html.escape(top_batter["player"])}</strong><small id="filteredBatterDetail">{top_batter["win_contribution_rating"]:.1f} win contribution rating</small></div>
      <div class="kpi"><span>Best bowler rating</span><strong id="filteredBowler">{html.escape(top_bowler["player"])}</strong><small id="filteredBowlerDetail">{top_bowler["win_contribution_rating"]:.1f} win contribution rating</small></div>
      <div class="kpi"><span>Top MVP</span><strong id="filteredMvp">{html.escape(top_mvp["player"]) if top_mvp else "—"}</strong><small id="filteredMvpDetail">{f'{top_mvp["mvp_rating"]:.1f} MVP rating · {top_mvp["mom_awards"]} awards' if top_mvp else "No MOM data"}</small></div>
    </div>
    <section class="wide rating-method-compact">
      <h2>Rating method</h2>
      <div class="metric-note" style="margin-bottom:0">Best batter and best bowler recalculate from active filters. <b>Batter rating</b> blends runs in wins, win run share, strike rate, average, and chase performance. <b>Bowler rating</b> blends wickets in wins, economy in wins, bowling strike rate, total wickets, and defense when protecting a target.</div>
    </section>
    <div class="creative-strip">
      <section class="creative-card">
        <h3>Match Outcome Dial</h3>
        <p>A quick visual split of chase vs defend wins for the active filter combination.</p>
        <div class="dial-wrap">
          <div class="dial" id="outcomeDial">
            <div class="dial-value" id="outcomeDialValue">{results["win_mode"]["chase_win_rate"]:.1f}%</div>
          </div>
          <div class="dial-legend">
            <div><span class="legend-dot chase"></span>Chase wins: <b id="chaseCountLabel">-</b></div>
            <div><span class="legend-dot defend"></span>Defend wins: <b id="defendCountLabel">-</b></div>
            <div>Total visible matches: <b id="totalCountLabel">-</b></div>
          </div>
        </div>
      </section>
      <section class="creative-card">
        <h3>Storyline Composer</h3>
        <p>Live narrative from your current filters to help pitch insights fast.</p>
        <div class="storyline-box" id="storylineBox">Apply filters to generate a contextual storyline.</div>
      </section>
    </div>
    <section class="wide leaderboards">
      <div class="leaderboard-head">
        <div>
          <h2>Player leaderboards</h2>
          <p>Switch between win-contribution ratings and traditional career totals for the filtered slice.</p>
        </div>
      </div>
      <nav class="lb-tab-bar" role="tablist" aria-label="Leaderboard type">
        <button type="button" class="lb-tab-btn active" role="tab" aria-selected="true" data-lb="lb-rating" id="lbBtnRating">Rating leaderboard</button>
        <button type="button" class="lb-tab-btn" role="tab" aria-selected="false" data-lb="lb-traditional" id="lbBtnTraditional">Traditional leaderboard</button>
      </nav>
      <div id="lb-rating" class="lb-panel active" role="tabpanel" aria-labelledby="lbBtnRating">
        <div class="table-grid">
          <div>
            <div class="leaderboard-head"><h3>Batter — win contribution</h3><button class="show-more" id="toggleBatters">Show more</button></div>
            <div id="batterTable"></div>
          </div>
          <div>
            <div class="leaderboard-head"><h3>Bowler — win contribution</h3><button class="show-more" id="toggleBowlers">Show more</button></div>
            <div id="bowlerTable"></div>
          </div>
        </div>
      </div>
      <div id="lb-traditional" class="lb-panel" role="tabpanel" aria-labelledby="lbBtnTraditional" hidden>
        <div class="metric-note">Classic totals and rates (runs, wickets, strike rate, economy) for the same filter set — sorted like standard cricket stats tables.</div>
        <div class="table-grid">
          <div>
            <div class="leaderboard-head"><h3>Batter — traditional</h3><button class="show-more" id="toggleBattersTraditional">Show more</button></div>
            <div id="batterTableTraditional"></div>
          </div>
          <div>
            <div class="leaderboard-head"><h3>Bowler — traditional</h3><button class="show-more" id="toggleBowlersTraditional">Show more</button></div>
            <div id="bowlerTableTraditional"></div>
          </div>
        </div>
      </div>
    </section>
    </div>
    <div id="tab-insights" class="tab-panel" role="tabpanel" aria-labelledby="tabBtnInsights" hidden>
    <p class="tab-intro">Match patterns and contextual edges — toss decisions, phase control, season trends, venues, and chase/defense specialists.</p>
    <div class="story">
      <div class="insight"><h2>Surprising insight</h2><p>{html.escape(results["surprise"])}</p></div>
      <div class="question-stack">
        <div class="question"><b>Toss question</b><span>Overall toss advantage is weak; toss decision explains more.</span></div>
        <div class="question"><b>Phase question</b><span>Death overs create the widest run-rate separation.</span></div>
        <div class="question"><b>Player question</b><span>Longevity leaders and high-impact specialists both surface in the rankings.</span></div>
      </div>
    </div>
    <div class="grid">
      <section class="wide toss-strip">
        <h2>Toss is neutral, decision is not</h2>
        <div class="toss-grid">
          <div class="toss-stat neutral">
            <span>Overall toss win rate</span>
            <strong id="tossOverallRate">{toss_overall:.1f}%</strong>
            <small>Toss winner also won the match — close to a coin flip at {toss_overall:.1f}%.</small>
          </div>
          <div class="toss-stat field">
            <span>Field first after toss</span>
            <strong id="tossFieldRate">{field_rate:.1f}%</strong>
            <small>When the toss winner chose to bowl first, they went on to win this often.</small>
          </div>
          <div class="toss-stat bat">
            <span>Bat first after toss</span>
            <strong id="tossBatRate">{bat_rate:.1f}%</strong>
            <small>When the toss winner chose to bat first, they went on to win this often.</small>
          </div>
          <div class="toss-callout">
            <b>Takeaway:</b> Winning the toss alone adds little edge. What you do after winning it — especially fielding first — lines up much better with winning.
          </div>
        </div>
      </section>
      <section class="chart-section subtle filter-frozen-wrap wide" id="phaseChartWrap">
        <div class="frozen-badge">Phase run-rate chart uses full dataset (ball-by-ball phase splits are not filterable in-browser).</div>
        <div class="frozen-content">
        <div class="chart-wrap">{svg_grouped_bar_chart(phase_labels, winner_rr, loser_rr, "Run rate by innings outcome and phase", "Winner innings", "Loser innings")}</div>
        <div class="phase-strip">{phase_cards}</div>
        </div>
      </section>
      <section class="wide">
        <div class="filter-frozen-wrap chart-section subtle" id="seasonChartWrap">
          <div class="frozen-badge">Season trend chart is fixed at full dataset; conclusion below updates with your filters.</div>
          <div class="frozen-content">
        <div class="chart-wrap">{svg_line_chart(season_labels, season_chase, season_toss, "Chase win rate and toss winner win rate by season", "Chase win rate", "Toss winner win rate")}</div>
          </div>
        </div>
        <div class="conclusion-panel" id="seasonConclusion">
          <b>Conclusion:</b>
          On average, chase win rate is <b>{avg_chase_rate:.1f}%</b> while toss-winner win rate is <b>{avg_toss_rate:.1f}%</b>, a gap of <b>{abs(avg_gap):.1f}</b> percentage points in favor of <b>{html.escape(stronger_factor)}</b>.
          Chasing outperformed toss-win impact in <b>{chase_above_toss_count}</b> of <b>{len(season_gaps)}</b> seasons, and chase effectiveness has <b>{html.escape(chase_trend)}</b>.
          Practically: the toss matters, but match context and chasing execution usually matter more.
        </div>
      </section>
      <section>
        <h2>Most chase-friendly venues</h2>
        <div class="metric-note">Chase win % means the share of decided matches at that venue won by the team batting second. A 68% venue means chasing teams won roughly 68 out of every 100 decided matches there. Venues below use a minimum threshold of 15 decided matches.</div>
        <div class="venue-list" id="venueListDynamic">
          {"".join(f'<div class="venue-row"><div><b>{html.escape(row["venue"])}</b><br><span>{row["chase_wins"]} chase wins / {row["matches"]} matches - {html.escape(row["tag"])}</span></div><strong>{row["chase_win_rate"]:.1f}%</strong></div>' for row in results["venue_chase"][:8])}
        </div>
      </section>
      <section class="filter-frozen-wrap wide" id="phaseGamesWrap">
        <h2>Phase games</h2>
        <div class="frozen-badge">Phase game metrics use full dataset aggregates.</div>
        <div class="frozen-content">
        <div class="metric-note"><b>What this shows:</b> Each IPL match split into three mini-games — Powerplay (1–6), Middle (7–15), Death (16–20). <b>Run-rate gap (RPO)</b> is winner run rate minus loser run rate in that phase; a higher gap means winners pull away more there. Wickets/inn shows whether the phase was won by scoring or by taking wickets.</div>
        <div class="phase-game-grid">{phase_game_cards}</div>
        </div>
      </section>
      <section class="wide">
        <h2>Chase Master And Defense Master</h2>
        <div class="metric-note">Chase rating highlights batters who repeatedly drive successful chases. Defense rating highlights bowlers who repeatedly close out defended totals. Updates with match filters.</div>
        <div class="table-grid">
          <div id="chaseMasterTable">{html_table(results["chase_master"], [("player", "Chase master"), ("chase_rating", "Chase rating"), ("chase_runs", "Chase runs"), ("chase_strike_rate", "Chase SR"), ("chase_average", "Chase Avg"), ("matches", "Matches")], 10)}</div>
          <div id="defenseMasterTable">{html_table(results["defense_master"], [("player", "Defense master"), ("defense_rating", "Defense rating"), ("defense_wickets", "Defend wkts"), ("defense_economy", "Defend eco"), ("win_wickets", "Wkts in wins"), ("matches", "Matches")], 10)}</div>
        </div>
      </section>
    </div>
    </div>

    <div id="tab-mvp" class="tab-panel" role="tabpanel" aria-labelledby="tabBtnMvp" hidden>
    <p class="tab-intro">Player-of-the-Match awards under your filters — who repeatedly delivers on the biggest stage and how often their team wins when they star.</p>
    <div class="mvp-hero">
      <section class="mvp-spotlight">
        <h2>MVP spotlight</h2>
        <p>Composite rating blends total MOM awards, share of MOMs in winning teams, and volume of winning-team performances.</p>
        <strong id="mvpSpotlightName">{html.escape(top_mvp["player"]) if top_mvp else "—"}</strong>
        <small id="mvpSpotlightDetail">{f'{top_mvp["mom_awards"]} MOM awards · {top_mvp["mom_win_rate"]:.1f}% in wins · {top_mvp["mvp_rating"]:.1f} rating' if top_mvp else "Adjust filters to rank MVPs"}</small>
      </section>
      <section class="creative-card">
        <h3>MVP method</h3>
        <p><b>MVP rating</b> = 45% award volume + 30% win-team rate + 25% winning-team MOM count. Updates live with season, team, venue, toss, and result filters.</p>
        <div class="metric-note" style="margin:0">When a team filter is active, only MOM performances for that franchise are counted.</div>
      </section>
    </div>
    <section class="wide leaderboards">
      <div class="leaderboard-head">
        <div>
          <h2>MVP leaderboard</h2>
          <p>Ranked by composite MVP rating for the active filter slice.</p>
        </div>
        <button class="show-more" id="toggleMvp">Show more</button>
      </div>
      <div id="mvpTable"></div>
    </section>
    <section class="wide">
      <h2>MOM awards by team</h2>
      <div class="metric-note">Which franchises collect the most Player-of-the-Match honours in the filtered match set.</div>
      <div id="mvpTeamTable"></div>
    </section>
    </div>

    <div id="tab-streak" class="tab-panel" role="tabpanel" aria-labelledby="tabBtnStreak" hidden>
    <p class="tab-intro">Momentum under your filters — longest winning runs, hot player spells, and whether wins were driven more by batting or bowling.</p>
    <div class="grid">
      <section class="wide">
        <h2>Streak analysis</h2>
        <div class="streak-board">
          <div class="streak-panel">
            <h3>Team win streaks</h3>
            <p class="panel-note">Longest consecutive wins in the filtered match set. Updates when you change season, team, venue, or result filters.</p>
            <div id="teamStreakTable">{team_streak_cards}</div>
          </div>
          <div class="streak-panel filter-frozen-wrap" id="playerStreakWrap">
            <div class="frozen-badge">Player streak tables use full career dataset when filters are active.</div>
            <div class="frozen-content">
              <h3>Batter 50+ streaks</h3>
              <p class="panel-note">Most consecutive matches with a 50+ score, plus career 50+ count.</p>
              {batter_streak_cards}
            </div>
          </div>
          <div class="streak-panel filter-frozen-wrap" id="playerStreakWrapBowling">
            <div class="frozen-badge">Player streak tables use full career dataset when filters are active.</div>
            <div class="frozen-content">
              <h3>Bowler hot spells</h3>
              <p class="panel-note">Longest runs of 2+ wickets per match and sub-6 economy matches.</p>
              {bowler_streak_cards}
            </div>
          </div>
        </div>
      </section>
      <section class="wide">
        <h2>What drives wins?</h2>
        <div class="metric-note">Each win is tagged by comparing <b>batting lift</b> (winner scoring above their own baseline) vs <b>bowling lift</b> (winner holding the opponent below their baseline). Updates with match filters.</div>
        <div class="driver-grid" id="winDriverList">
          <div class="driver-chip batting">
            <b>Batting-led wins</b>
            <span>Winner's batting overperformance was the bigger edge.</span>
            <strong id="driverBatting">{results["win_driver"]["shares"].get("Batting-led", 0):.1f}%</strong>
          </div>
          <div class="driver-chip bowling">
            <b>Bowling-led wins</b>
            <span>Winner's bowling suppression was the bigger edge.</span>
            <strong id="driverBowling">{results["win_driver"]["shares"].get("Bowling-led", 0):.1f}%</strong>
          </div>
          <div class="driver-chip balanced">
            <b>Balanced wins</b>
            <span>Batting and bowling lifts were similarly strong.</span>
            <strong id="driverBalanced">{results["win_driver"]["shares"].get("Balanced", 0):.1f}%</strong>
          </div>
        </div>
      </section>
    </div>
    </div>
  </main>
  <footer>Built from ball-by-ball CSV aggregates. Legal balls exclude wides and no-balls; bowler runs exclude byes and leg byes.</footer>
  <script>
    const DATA = {dashboard_json};
    let batterExpanded = false;
    let bowlerExpanded = false;
    let batterTraditionalExpanded = false;
    let bowlerTraditionalExpanded = false;

    const fmt = new Intl.NumberFormat("en-IN");
    const pctFmt = new Intl.NumberFormat("en-IN", {{ maximumFractionDigits: 1 }});
    const filters = {{
      season: document.getElementById("seasonFilter"),
      team: document.getElementById("teamFilter"),
      venue: document.getElementById("venueFilter"),
      toss: document.getElementById("tossFilter"),
      mode: document.getElementById("modeFilter"),
      threshold: document.getElementById("thresholdFilter")
    }};

    function filterMatches() {{
      return DATA.matches.filter(match => {{
        if (filters.season.value !== "All" && match.season !== filters.season.value) return false;
        if (filters.team.value !== "All" && match.team1 !== filters.team.value && match.team2 !== filters.team.value) return false;
        if (filters.venue.value !== "All" && match.venue !== filters.venue.value) return false;
        if (filters.toss.value !== "All" && match.toss_decision !== filters.toss.value) return false;
        if (filters.mode.value !== "All" && match.win_mode !== filters.mode.value) return false;
        return true;
      }});
    }}

    function capScore(value, benchmark, cap = 100) {{
      return Math.min(cap, benchmark ? value / benchmark * cap : 0);
    }}

    function emptyBatter(player) {{
      return {{
        player,
        matches: new Set(),
        runs: 0,
        balls: 0,
        dismissals: 0,
        winRuns: 0,
        winBalls: 0,
        winDismissals: 0,
        winTeamRuns: 0,
        chaseRuns: 0,
        chaseBalls: 0,
        chaseDismissals: 0,
        chaseTeamRuns: 0
      }};
    }}

    function emptyBowler(player) {{
      return {{
        player,
        matches: new Set(),
        balls: 0,
        runs: 0,
        wickets: 0,
        winBalls: 0,
        winRuns: 0,
        winWickets: 0,
        defenseBalls: 0,
        defenseRuns: 0,
        defenseWickets: 0
      }};
    }}

    function aggregateBatters(matches) {{
      const matchIds = new Set(matches.map(match => match.match_id));
      const selectedTeam = filters.team.value;
      const grouped = new Map();
      DATA.batterMatches.forEach(row => {{
        if (!matchIds.has(row.match_id)) return;
        if (selectedTeam !== "All" && row.team !== selectedTeam) return;
        if (!grouped.has(row.player)) grouped.set(row.player, emptyBatter(row.player));
        const out = grouped.get(row.player);
        out.matches.add(row.match_id);
        out.runs += row.runs;
        out.balls += row.balls;
        out.dismissals += row.dismissals;
        if (row.is_win) {{
          out.winRuns += row.runs;
          out.winBalls += row.balls;
          out.winDismissals += row.dismissals;
          out.winTeamRuns += row.team_runs;
        }}
        if (row.is_chase_win) {{
          out.chaseRuns += row.runs;
          out.chaseBalls += row.balls;
          out.chaseDismissals += row.dismissals;
          out.chaseTeamRuns += row.team_runs;
        }}
      }});
      return [...grouped.values()].map(row => {{
        const strikeRate = row.balls ? row.runs / row.balls * 100 : 0;
        const average = row.dismissals ? row.runs / row.dismissals : row.runs;
        const winShare = row.winTeamRuns ? row.winRuns / row.winTeamRuns * 100 : 0;
        const chaseShare = row.chaseTeamRuns ? row.chaseRuns / row.chaseTeamRuns * 100 : 0;
        const chaseStrikeRate = row.chaseBalls ? row.chaseRuns / row.chaseBalls * 100 : 0;
        const chaseAverage = row.chaseDismissals ? row.chaseRuns / row.chaseDismissals : row.chaseRuns;
        const winRating =
          capScore(row.winRuns, 900) * 0.30 +
          capScore(row.runs ? row.winRuns / row.runs * 100 : 0, 65) * 0.20 +
          capScore(winShare, 18) * 0.25 +
          capScore(strikeRate, 155) * 0.15 +
          capScore(average, 45) * 0.10;
        const chaseRating =
          capScore(row.chaseRuns, 450) * 0.35 +
          capScore(chaseStrikeRate, 155) * 0.25 +
          capScore(chaseAverage, 50) * 0.20 +
          capScore(chaseShare, 18) * 0.20;
        return {{
          player: row.player,
          matches: row.matches.size,
          runs: row.runs,
          balls: row.balls,
          strike_rate: strikeRate,
          average,
          win_contribution_rating: winRating,
          chase_rating: chaseRating,
          chase_runs: row.chaseRuns,
          chase_strike_rate: chaseStrikeRate,
          chase_average: chaseAverage,
          win_share: winShare
        }};
      }}).sort((a, b) => b.win_contribution_rating - a.win_contribution_rating || b.chase_rating - a.chase_rating);
    }}

    function aggregateBowlers(matches) {{
      const matchIds = new Set(matches.map(match => match.match_id));
      const selectedTeam = filters.team.value;
      const grouped = new Map();
      DATA.bowlerMatches.forEach(row => {{
        if (!matchIds.has(row.match_id)) return;
        if (selectedTeam !== "All" && row.team !== selectedTeam) return;
        if (!grouped.has(row.player)) grouped.set(row.player, emptyBowler(row.player));
        const out = grouped.get(row.player);
        out.matches.add(row.match_id);
        out.balls += row.balls;
        out.runs += row.runs;
        out.wickets += row.wickets;
        if (row.is_win) {{
          out.winBalls += row.balls;
          out.winRuns += row.runs;
          out.winWickets += row.wickets;
        }}
        if (row.is_defend_win) {{
          out.defenseBalls += row.balls;
          out.defenseRuns += row.runs;
          out.defenseWickets += row.wickets;
        }}
      }});
      return [...grouped.values()].map(row => {{
        const economy = row.balls ? row.runs / row.balls * 6 : 0;
        const winEconomy = row.winBalls ? row.winRuns / row.winBalls * 6 : 9;
        const winStrikeRate = row.winWickets ? row.winBalls / row.winWickets : 22;
        const defenseEconomy = row.defenseBalls ? row.defenseRuns / row.defenseBalls * 6 : 9;
        const defenseStrikeRate = row.defenseWickets ? row.defenseBalls / row.defenseWickets : 22;
        const winRating =
          capScore(row.winWickets, 35) * 0.35 +
          capScore(9 - Math.min(winEconomy, 9), 3) * 0.25 +
          capScore(22 - Math.min(winStrikeRate, 22), 8) * 0.20 +
          capScore(row.wickets, 60) * 0.20;
        const defenseRating =
          capScore(row.defenseWickets, 24) * 0.40 +
          capScore(9 - Math.min(defenseEconomy, 9), 3) * 0.30 +
          capScore(22 - Math.min(defenseStrikeRate, 22), 8) * 0.20 +
          capScore(row.defenseBalls, 420) * 0.10;
        const bowlingStrikeRate = row.wickets ? row.balls / row.wickets : 0;
        return {{
          player: row.player,
          matches: row.matches.size,
          balls: row.balls,
          wickets: row.wickets,
          overs: row.balls / 6,
          economy,
          bowling_strike_rate: bowlingStrikeRate,
          win_wickets: row.winWickets,
          win_contribution_rating: winRating,
          defense_rating: defenseRating,
          defense_wickets: row.defenseWickets,
          defense_economy: defenseEconomy,
          defense_balls: row.defenseBalls
        }};
      }}).sort((a, b) => b.win_contribution_rating - a.win_contribution_rating || b.defense_rating - a.defense_rating);
    }}

    let activeTab = "tab-main";
    let mvpExpanded = false;

    function aggregateMvp(matches) {{
      const matchIds = new Set(matches.map(match => match.match_id));
      const selectedTeam = filters.team.value;
      const grouped = new Map();
      DATA.momMatches.forEach(row => {{
        if (!matchIds.has(row.match_id)) return;
        if (selectedTeam !== "All" && row.team !== selectedTeam) return;
        if (!grouped.has(row.player)) grouped.set(row.player, {{ player: row.player, mom_awards: 0, mom_in_wins: 0, teams: new Set() }});
        const out = grouped.get(row.player);
        out.mom_awards += 1;
        if (row.won_match) out.mom_in_wins += 1;
        if (row.team) out.teams.add(row.team);
      }});
      return [...grouped.values()].map(row => {{
        const momWinRate = row.mom_awards ? row.mom_in_wins / row.mom_awards * 100 : 0;
        const mvpRating =
          capScore(row.mom_awards, 12) * 0.45 +
          capScore(momWinRate, 95) * 0.30 +
          capScore(row.mom_in_wins, 10) * 0.25;
        return {{
          player: row.player,
          mom_awards: row.mom_awards,
          mom_in_wins: row.mom_in_wins,
          mom_win_rate: momWinRate,
          mvp_rating: mvpRating,
          teams: row.teams.size
        }};
      }}).sort((a, b) => b.mvp_rating - a.mvp_rating || b.mom_awards - a.mom_awards);
    }}

    function aggregateMvpByTeam(matches) {{
      const matchIds = new Set(matches.map(match => match.match_id));
      const grouped = new Map();
      DATA.momMatches.forEach(row => {{
        if (!matchIds.has(row.match_id)) return;
        if (!row.team) return;
        if (!grouped.has(row.team)) grouped.set(row.team, {{ team: row.team, mom_awards: 0, mom_in_wins: 0 }});
        const out = grouped.get(row.team);
        out.mom_awards += 1;
        if (row.won_match) out.mom_in_wins += 1;
      }});
      return [...grouped.values()].sort((a, b) => b.mom_awards - a.mom_awards || b.mom_in_wins - a.mom_in_wins).slice(0, 12);
    }}

    function renderMvp(matches) {{
      const rows = aggregateMvp(matches);
      const top = rows[0];
      document.getElementById("filteredMvp").textContent = top ? top.player : "—";
      document.getElementById("filteredMvpDetail").textContent = top
        ? `${{pctFmt.format(top.mvp_rating)}} MVP rating · ${{fmt.format(top.mom_awards)}} awards`
        : "No MOM data in slice";
      document.getElementById("mvpSpotlightName").textContent = top ? top.player : "—";
      document.getElementById("mvpSpotlightDetail").textContent = top
        ? `${{fmt.format(top.mom_awards)}} MOM awards · ${{pctFmt.format(top.mom_win_rate)}}% in wins · ${{pctFmt.format(top.mvp_rating)}} rating`
        : "Adjust filters to rank MVPs";
      const shown = rows.slice(0, mvpExpanded ? 25 : 10).map((row, index) => ({{ ...row, rank: index + 1 }}));
      document.getElementById("mvpTable").innerHTML = rowsToTable(shown, [
        {{ key: "rank", label: "#" }},
        {{ key: "player", label: "Player" }},
        {{ key: "mvp_rating", label: "MVP rating", format: value => pctFmt.format(value) }},
        {{ key: "mom_awards", label: "MOM awards", format: value => fmt.format(value) }},
        {{ key: "mom_in_wins", label: "MOM in wins", format: value => fmt.format(value) }},
        {{ key: "mom_win_rate", label: "Win-team %", format: value => `${{pctFmt.format(value)}}%` }}
      ]) || "<p>No MOM data for this filter slice.</p>";
      document.getElementById("toggleMvp").textContent = mvpExpanded ? "Show less" : "Show more";
      const teamRows = aggregateMvpByTeam(matches);
      document.getElementById("mvpTeamTable").innerHTML = rowsToTable(teamRows, [
        {{ key: "team", label: "Team" }},
        {{ key: "mom_awards", label: "MOM awards", format: value => fmt.format(value) }},
        {{ key: "mom_in_wins", label: "MOM in wins", format: value => fmt.format(value) }}
      ]) || "<p>No team MOM data for this filter slice.</p>";
    }}


    function matchFiltersActive() {{
      return (
        filters.season.value !== "All" ||
        filters.team.value !== "All" ||
        filters.venue.value !== "All" ||
        filters.toss.value !== "All" ||
        filters.mode.value !== "All"
      );
    }}

    function setFrozenSections(active) {{
      ["phaseChartWrap", "seasonChartWrap", "phaseGamesWrap", "playerStreakWrap", "playerStreakWrapBowling"].forEach(id => {{
        const el = document.getElementById(id);
        if (el) el.classList.toggle("is-frozen", active);
      }});
    }}

    function updateFilterChrome() {{
      const onMain = activeTab === "tab-main" || activeTab === "tab-mvp";
      const notice = document.getElementById("filterScopeNotice");
      const thresholdLabel = document.getElementById("thresholdFilterLabel");
      thresholdLabel.classList.toggle("filter-disabled", !onMain);
      filters.threshold.disabled = !onMain;
      const frozen = matchFiltersActive();
      setFrozenSections(frozen);
      if (onMain) {{
        notice.hidden = true;
      }} else {{
        notice.hidden = false;
        notice.textContent = frozen
          ? "Match filters are applied to toss split, venues, season conclusion, chase/defense masters, team streaks, and win-driver shares. Phase charts and player career streak tables stay on full dataset."
          : "No match filters active — all sections show full dataset values.";
      }}
    }}

    function tossDecisionRates(matches) {{
      const bucket = {{
        field: {{ total: 0, wins: 0 }},
        bat: {{ total: 0, wins: 0 }}
      }};
      matches.forEach(match => {{
        const key = match.toss_decision;
        if (!bucket[key]) return;
        bucket[key].total += 1;
        if (match.toss_winner === match.winner) bucket[key].wins += 1;
      }});
      return {{
        field: bucket.field.total ? bucket.field.wins / bucket.field.total * 100 : 0,
        bat: bucket.bat.total ? bucket.bat.wins / bucket.bat.total * 100 : 0
      }};
    }}

    function venueChaseRows(matches) {{
      const grouped = new Map();
      matches.forEach(match => {{
        if (!grouped.has(match.venue)) grouped.set(match.venue, {{ matches: 0, chaseWins: 0 }});
        const row = grouped.get(match.venue);
        row.matches += 1;
        if (match.win_mode === "Chase") row.chaseWins += 1;
      }});
      const minMatches = matches.length < 80 ? 3 : 8;
      return [...grouped.entries()]
        .map(([venue, row]) => ({{
          venue,
          matches: row.matches,
          chase_wins: row.chaseWins,
          chase_win_rate: row.matches ? row.chaseWins / row.matches * 100 : 0
        }}))
        .filter(row => row.matches >= minMatches)
        .sort((a, b) => b.chase_win_rate - a.chase_win_rate)
        .slice(0, 8);
    }}

    function seasonConclusionText(matches) {{
      if (!matches.length) return "No matches match the current filters.";
      const bySeason = new Map();
      matches.forEach(match => {{
        if (!bySeason.has(match.season)) bySeason.set(match.season, {{ total: 0, chase: 0, tossWins: 0 }});
        const row = bySeason.get(match.season);
        row.total += 1;
        if (match.win_mode === "Chase") row.chase += 1;
        if (match.toss_winner === match.winner) row.tossWins += 1;
      }});
      const seasons = [...bySeason.entries()].sort((a, b) => a[0].localeCompare(b[0]));
      const chaseRates = seasons.map(([, row]) => row.chase / row.total * 100);
      const tossRates = seasons.map(([, row]) => row.tossWins / row.total * 100);
      const avgChase = chaseRates.reduce((a, b) => a + b, 0) / chaseRates.length;
      const avgToss = tossRates.reduce((a, b) => a + b, 0) / tossRates.length;
      const gap = Math.abs(avgChase - avgToss);
      const stronger = avgChase >= avgToss ? "chasing conditions" : "toss advantage";
      const chaseAbove = chaseRates.filter((rate, index) => rate > tossRates[index]).length;
      const trend = chaseRates.length > 1
        ? chaseRates[chaseRates.length - 1] - chaseRates[0] >= 2
          ? "improved over time"
          : chaseRates[0] - chaseRates[chaseRates.length - 1] >= 2
            ? "declined over time"
            : "remained broadly stable"
        : "remained broadly stable";
      return `On average, chase win rate is ${{pctFmt.format(avgChase)}}% while toss-winner win rate is ${{pctFmt.format(avgToss)}}%, a gap of ${{pctFmt.format(gap)}} points in favor of ${{stronger}}. Chasing outperformed toss-win impact in ${{chaseAbove}} of ${{seasons.length}} visible seasons, and chase effectiveness has ${{trend}}.`;
    }}

    function winDriverShares(matches) {{
      const ids = new Set(matches.map(match => match.match_id));
      const rows = DATA.winDrivers.filter(row => ids.has(row.match_id));
      const counts = {{ "Batting-led": 0, "Bowling-led": 0, Balanced: 0 }};
      rows.forEach(row => {{ counts[row.driver] += 1; }});
      const total = rows.length || 1;
      return {{
        batting: counts["Batting-led"] / total * 100,
        bowling: counts["Bowling-led"] / total * 100,
        balanced: counts.Balanced / total * 100
      }};
    }}

    function teamStreakRows(matches) {{
      const sorted = [...matches].sort((a, b) => a.date.localeCompare(b.date) || a.match_id.localeCompare(b.match_id));
      const current = new Map();
      const best = new Map();
      sorted.forEach(match => {{
        [match.team1, match.team2].forEach(team => {{
          if (!current.has(team)) current.set(team, 0);
          if (!best.has(team)) best.set(team, 0);
          if (match.winner === team) {{
            current.set(team, current.get(team) + 1);
            best.set(team, Math.max(best.get(team), current.get(team)));
          }} else {{
            current.set(team, 0);
          }}
        }});
      }});
      return [...best.entries()]
        .map(([team, max_win_streak]) => ({{ team, max_win_streak }}))
        .sort((a, b) => b.max_win_streak - a.max_win_streak)
        .slice(0, 10);
    }}

    function streakCardsHtml(rows, nameKey, valueKey, valueLabel, detailFn) {{
      if (!rows.length) return '<p class="streak-empty">No data for this slice.</p>';
      return `<div class="streak-rank-list">${{rows.map((row, index) => {{
        const rank = index + 1;
        const detail = detailFn ? `<span class="streak-detail">${{detailFn(row)}}</span>` : "";
        return `<div class="streak-card rank-${{rank}}"><div class="streak-rank">${{rank}}</div><div class="streak-body"><strong>${{row[nameKey]}}</strong>${{detail}}</div><div class="streak-value"><span>${{valueLabel}}</span><b>${{fmt.format(row[valueKey])}}</b></div></div>`;
      }}).join("")}}</div>`;
    }}

    function renderInsights(matches) {{
      const toss = tossDecisionRates(matches);
      const tossWins = matches.filter(match => match.toss_winner === match.winner).length;
      const tossOverall = matches.length ? tossWins / matches.length * 100 : 0;
      document.getElementById("tossOverallRate").textContent = `${{pctFmt.format(tossOverall)}}%`;
      document.getElementById("tossFieldRate").textContent = `${{pctFmt.format(toss.field)}}%`;
      document.getElementById("tossBatRate").textContent = `${{pctFmt.format(toss.bat)}}%`;
      const venues = venueChaseRows(matches);
      document.getElementById("venueListDynamic").innerHTML = venues.length
        ? venues.map(row => `<div class="venue-row"><div><b>${{row.venue}}</b><br><span>${{row.chase_wins}} chase wins / ${{row.matches}} matches</span></div><strong>${{pctFmt.format(row.chase_win_rate)}}%</strong></div>`).join("")
        : `<div class="venue-row"><div><b>No venue meets threshold</b><br><span>Try broader filters</span></div><strong>-</strong></div>`;
      document.getElementById("seasonConclusion").innerHTML = `<b>Conclusion:</b> ${{seasonConclusionText(matches)}} Practically: the toss matters, but match context and chasing execution usually matter more.`;
      const chaseMasters = aggregateBatters(matches)
        .filter(row => row.chase_runs >= 40 && row.chase_rating > 0)
        .sort((a, b) => b.chase_rating - a.chase_rating || b.chase_runs - a.chase_runs)
        .slice(0, 10);
      const defenseMasters = aggregateBowlers(matches)
        .filter(row => row.defense_balls >= 24 && row.defense_rating > 0)
        .sort((a, b) => b.defense_rating - a.defense_rating || b.defense_wickets - a.defense_wickets)
        .slice(0, 10);
      document.getElementById("chaseMasterTable").innerHTML = rowsToTable(chaseMasters, [
        {{ key: "player", label: "Chase master" }},
        {{ key: "chase_rating", label: "Chase rating", format: value => pctFmt.format(value) }},
        {{ key: "chase_runs", label: "Chase runs", format: value => fmt.format(value) }},
        {{ key: "chase_strike_rate", label: "Chase SR", format: value => pctFmt.format(value) }},
        {{ key: "chase_average", label: "Chase Avg", format: value => pctFmt.format(value) }},
        {{ key: "matches", label: "Matches", format: value => fmt.format(value) }}
      ]) || "<p>No qualified batters in this filter slice.</p>";
      document.getElementById("defenseMasterTable").innerHTML = rowsToTable(defenseMasters, [
        {{ key: "player", label: "Defense master" }},
        {{ key: "defense_rating", label: "Defense rating", format: value => pctFmt.format(value) }},
        {{ key: "defense_wickets", label: "Defend wkts", format: value => fmt.format(value) }},
        {{ key: "defense_economy", label: "Defend eco", format: value => pctFmt.format(value) }},
        {{ key: "win_wickets", label: "Wkts in wins", format: value => fmt.format(value) }},
        {{ key: "matches", label: "Matches", format: value => fmt.format(value) }}
      ]) || "<p>No qualified bowlers in this filter slice.</p>";
    }}

    function renderStreak(matches) {{
      const shares = winDriverShares(matches);
      document.getElementById("driverBatting").textContent = `${{pctFmt.format(shares.batting)}}%`;
      document.getElementById("driverBowling").textContent = `${{pctFmt.format(shares.bowling)}}%`;
      document.getElementById("driverBalanced").textContent = `${{pctFmt.format(shares.balanced)}}%`;
      const teamRows = teamStreakRows(matches);
      document.getElementById("teamStreakTable").innerHTML = streakCardsHtml(
        teamRows,
        "team",
        "max_win_streak",
        "Win streak"
      );
    }}

    function rowsToTable(rows, columns) {{
      const head = columns.map(col => `<th>${{col.label}}</th>`).join("");
      const body = rows.map(row => `<tr>${{columns.map(col => `<td>${{col.format ? col.format(row[col.key], row) : row[col.key]}}</td>`).join("")}}</tr>`).join("");
      return `<table><thead><tr>${{head}}</tr></thead><tbody>${{body}}</tbody></table>`;
    }}

    function renderLeaderboards(matches) {{
      const minMatches = Number(filters.threshold.value);
      const batterPool = aggregateBatters(matches).filter(row => row.matches >= minMatches);
      const bowlerPool = aggregateBowlers(matches).filter(row => row.matches >= minMatches);
      const ratingBatters = batterPool.slice(0, batterExpanded ? 30 : 10).map((row, index) => ({{ ...row, rank: index + 1 }}));
      const ratingBowlers = bowlerPool.slice(0, bowlerExpanded ? 30 : 10).map((row, index) => ({{ ...row, rank: index + 1 }}));
      const topBatter = batterPool[0];
      const topBowler = bowlerPool[0];
      document.getElementById("filteredBatter").textContent = topBatter ? topBatter.player : "No player";
      document.getElementById("filteredBatterDetail").textContent = topBatter ? `${{pctFmt.format(topBatter.win_contribution_rating)}} win rating from ${{fmt.format(topBatter.runs)}} runs` : "No qualified batter";
      document.getElementById("filteredBowler").textContent = topBowler ? topBowler.player : "No player";
      document.getElementById("filteredBowlerDetail").textContent = topBowler ? `${{pctFmt.format(topBowler.win_contribution_rating)}} win rating from ${{fmt.format(topBowler.wickets)}} wickets` : "No qualified bowler";
      document.getElementById("batterTable").innerHTML = rowsToTable(ratingBatters, [
        {{ key: "rank", label: "#" }},
        {{ key: "player", label: "Batter" }},
        {{ key: "win_contribution_rating", label: "Win rating", format: value => pctFmt.format(value) }},
        {{ key: "chase_rating", label: "Chase", format: value => pctFmt.format(value) }},
        {{ key: "win_share", label: "Win run share", format: value => `${{pctFmt.format(value)}}%` }},
        {{ key: "runs", label: "Runs", format: value => fmt.format(value) }}
      ]);
      document.getElementById("bowlerTable").innerHTML = rowsToTable(ratingBowlers, [
        {{ key: "rank", label: "#" }},
        {{ key: "player", label: "Bowler" }},
        {{ key: "win_contribution_rating", label: "Win rating", format: value => pctFmt.format(value) }},
        {{ key: "defense_rating", label: "Defense", format: value => pctFmt.format(value) }},
        {{ key: "win_wickets", label: "Wkts in wins", format: value => fmt.format(value) }},
        {{ key: "economy", label: "Eco", format: value => pctFmt.format(value) }}
      ]);
      document.getElementById("toggleBatters").textContent = batterExpanded ? "Show less" : "Show more";
      document.getElementById("toggleBowlers").textContent = bowlerExpanded ? "Show less" : "Show more";

      const traditionalBatters = [...batterPool]
        .sort((a, b) => b.runs - a.runs || b.strike_rate - a.strike_rate)
        .slice(0, batterTraditionalExpanded ? 30 : 10)
        .map((row, index) => ({{ ...row, rank: index + 1 }}));
      const traditionalBowlers = [...bowlerPool]
        .sort((a, b) => b.wickets - a.wickets || a.economy - b.economy)
        .slice(0, bowlerTraditionalExpanded ? 30 : 10)
        .map((row, index) => ({{ ...row, rank: index + 1 }}));

      document.getElementById("batterTableTraditional").innerHTML = rowsToTable(traditionalBatters, [
        {{ key: "rank", label: "#" }},
        {{ key: "player", label: "Batter" }},
        {{ key: "runs", label: "Runs", format: value => fmt.format(value) }},
        {{ key: "balls", label: "Balls", format: value => fmt.format(value) }},
        {{ key: "strike_rate", label: "SR", format: value => pctFmt.format(value) }},
        {{ key: "average", label: "Avg", format: value => pctFmt.format(value) }},
        {{ key: "matches", label: "Matches", format: value => fmt.format(value) }}
      ]);
      document.getElementById("bowlerTableTraditional").innerHTML = rowsToTable(traditionalBowlers, [
        {{ key: "rank", label: "#" }},
        {{ key: "player", label: "Bowler" }},
        {{ key: "wickets", label: "Wickets", format: value => fmt.format(value) }},
        {{ key: "overs", label: "Overs", format: value => pctFmt.format(value) }},
        {{ key: "economy", label: "Economy", format: value => pctFmt.format(value) }},
        {{ key: "bowling_strike_rate", label: "Bowl SR", format: value => pctFmt.format(value) }},
        {{ key: "matches", label: "Matches", format: value => fmt.format(value) }}
      ]);
      document.getElementById("toggleBattersTraditional").textContent = batterTraditionalExpanded ? "Show less" : "Show more";
      document.getElementById("toggleBowlersTraditional").textContent = bowlerTraditionalExpanded ? "Show less" : "Show more";
    }}

    function switchLeaderboardTab(panelId) {{
      document.querySelectorAll(".lb-panel").forEach(panel => {{
        const active = panel.id === panelId;
        panel.classList.toggle("active", active);
        panel.hidden = !active;
      }});
      document.querySelectorAll(".lb-tab-btn").forEach(btn => {{
        const active = btn.dataset.lb === panelId;
        btn.classList.toggle("active", active);
        btn.setAttribute("aria-selected", active ? "true" : "false");
      }});
    }}

    function renderFilters() {{
      const matches = filterMatches();
      const chaseWins = matches.filter(match => match.win_mode === "Chase").length;
      const defendWins = matches.filter(match => match.win_mode === "Defend").length;
      const chaseRate = matches.length ? (chaseWins / matches.length * 100) : 0;
      const dial = document.getElementById("outcomeDial");
      document.getElementById("filteredMatches").textContent = fmt.format(matches.length);
      document.getElementById("filteredChase").textContent = `${{pctFmt.format(chaseRate)}}%`;
      dial.style.setProperty("--chase", chaseRate.toFixed(1));
      document.getElementById("outcomeDialValue").textContent = `${{pctFmt.format(chaseRate)}}%`;
      document.getElementById("chaseCountLabel").textContent = fmt.format(chaseWins);
      document.getElementById("defendCountLabel").textContent = fmt.format(defendWins);
      document.getElementById("totalCountLabel").textContent = fmt.format(matches.length);
      const teamText = filters.team.value === "All" ? "all teams" : filters.team.value;
      const venueText = filters.venue.value === "All" ? "all venues" : filters.venue.value;
      const seasonText = filters.season.value === "All" ? "all seasons" : filters.season.value;
      const modeHint = chaseRate >= 55 ? "chasing is clearly favored." : chaseRate <= 45 ? "defending has the edge." : "the format appears balanced.";
      document.getElementById("storylineBox").textContent = `Across ${{seasonText}}, for ${{teamText}} at ${{venueText}}, there are ${{fmt.format(matches.length)}} filtered matches with a chase win rate of ${{pctFmt.format(chaseRate)}}% - ${{modeHint}}`;
      renderLeaderboards(matches);
      renderMvp(matches);
      renderInsights(matches);
      renderStreak(matches);
      updateFilterChrome();
    }}

    function switchTab(tabId) {{
      activeTab = tabId;
      document.querySelectorAll(".tab-panel").forEach(panel => {{
        const active = panel.id === tabId;
        panel.classList.toggle("active", active);
        panel.hidden = !active;
      }});
      document.querySelectorAll(".tab-btn").forEach(btn => {{
        const active = btn.dataset.tab === tabId;
        btn.classList.toggle("active", active);
        btn.setAttribute("aria-selected", active ? "true" : "false");
      }});
      updateFilterChrome();
    }}

    document.querySelectorAll(".tab-btn").forEach(btn => {{
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    }});

    document.querySelectorAll(".lb-tab-btn").forEach(btn => {{
      btn.addEventListener("click", () => switchLeaderboardTab(btn.dataset.lb));
    }});

    Object.values(filters).forEach(filter => filter.addEventListener("change", renderFilters));
    document.getElementById("toggleBatters").addEventListener("click", () => {{
      batterExpanded = !batterExpanded;
      renderLeaderboards(filterMatches());
    }});
    document.getElementById("toggleBowlers").addEventListener("click", () => {{
      bowlerExpanded = !bowlerExpanded;
      renderLeaderboards(filterMatches());
    }});
    document.getElementById("toggleBattersTraditional").addEventListener("click", () => {{
      batterTraditionalExpanded = !batterTraditionalExpanded;
      renderLeaderboards(filterMatches());
    }});
    document.getElementById("toggleBowlersTraditional").addEventListener("click", () => {{
      bowlerTraditionalExpanded = !bowlerTraditionalExpanded;
      renderLeaderboards(filterMatches());
    }});

    document.getElementById("toggleMvp").addEventListener("click", () => {{
      mvpExpanded = !mvpExpanded;
      renderMvp(filterMatches());
    }});

    renderFilters();
  </script>
</body>
</html>
"""
    (DASHBOARD_DIR / "index.html").write_text(dashboard, encoding="utf-8")
