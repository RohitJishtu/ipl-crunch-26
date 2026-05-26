# IPL Crunch '26

Ball-by-ball IPL analytics for the Wooble **IPL Crunch '26** challenge: toss impact, phase control, player ratings, MVP tracking, and an interactive static dashboard.

## Submission links

Use these in the IPL Crunch '26 submission form:

| Field | Link |
|-------|------|
| **GitHub repository** | https://github.com/RohitJishtu/ipl-crunch-26 |
| **Live dashboard** | https://rohitjishtu.github.io/ipl-crunch-26/dashboard/index.html |
| **Analysis report** | https://github.com/RohitJishtu/ipl-crunch-26/blob/main/reports/ipl_crunch_analysis_report.md |

**Key insight:** The toss is nearly neutral (50.5% win rate), but what you do after winning it matters more — field-first toss winners win **53.7%** vs **44.3%** for bat-first. **Death Overs** has the largest winner–loser run-rate gap (**1.92 RPO**).

The live dashboard is hosted on **GitHub Pages** (free for public repos). After you rebuild locally, commit and push to `main`; Pages redeploys in about 1–2 minutes.

## Quick start

```bash
# From the project root
cd scripts
python3 build_ipl_analysis.py
```

This generates:

| Output | Description |
|--------|-------------|
| `dashboard/index.html` | Interactive dashboard (open in any browser) |
| `reports/ipl_crunch_analysis_report.md` | Written analysis report |
| `outputs/analysis_summary.json` | Full aggregated JSON |
| `outputs/*.csv` | Leaderboards, streaks, aliases, MVP tables |

## Requirements

- **Python 3.10+** (3.11+ recommended)
- **No third-party packages** — stdlib only (`csv`, `json`, `pathlib`, `collections`, `difflib`, …)
- A modern web browser for the dashboard

Optional: `jq` for inspecting JSON from the terminal.

## Project layout

```
IPL_Hachathon/
├── data/                          # Source ball-by-ball CSV
├── scripts/
│   ├── build_ipl_analysis.py      # CLI entrypoint
│   └── ipl_crunch/
│       ├── aggregator.py          # Single-pass CSV aggregation
│       ├── ratings.py             # Batter/bowler/MVP rating formulas
│       ├── teams.py               # Franchise name normalization
│       ├── venues.py              # Stadium name normalization
│       ├── charts.py              # Inline SVG chart helpers
│       ├── tables.py              # Markdown/HTML table helpers
│       ├── report.py              # Markdown report writer
│       ├── dashboard.py           # HTML dashboard generator
│       └── outputs.py             # CSV/JSON export
├── dashboard/index.html           # Generated dashboard
├── reports/                       # Generated report
└── outputs/                       # Generated CSV + JSON
```

## Dashboard

Open `dashboard/index.html` locally (double-click or `open dashboard/index.html` on macOS).

**Tabs**

1. **Home** — KPIs (matches, chase rate, best batter/bowler ratings, top MVP), leaderboards, outcome dial
2. **Insights** — Toss split, phase charts, season trends, venues, chase/defense masters
3. **MVP** — Player-of-the-Match leaderboard, spotlight, MOM by team (filter-aware)
4. **Streak Analysis** — Win streaks, win drivers, career streak tables

**Filters** (client-side): season, team, venue, toss decision, result type, player match threshold.

Team and venue labels in the source CSV are normalized automatically (see `outputs/team_aliases.csv` and `outputs/venue_aliases.csv`).

## Data cleaning notes

- **Teams**: franchise renames merged (e.g. Kings XI Punjab → Punjab Kings, Delhi Daredevils → Delhi Capitals, RCB Bangalore → Royal Challengers Bengaluru).
- **Venues**: similar stadium strings merged via string similarity.
- **Legal balls**: wides and no-balls excluded from run-rate and strike-rate calculations.
- **Bowler economy**: byes and leg byes excluded from runs conceded.

## Key metrics

| Metric | Meaning |
|--------|---------|
| Win contribution rating | Batter/bowler impact in winning matches |
| Chase / Defense rating | Specialists in successful chases or defended totals |
| MVP rating | 45% MOM volume + 30% win-team rate + 25% MOM-in-wins count |
| Win driver | Whether a win was batting-led, bowling-led, or balanced |

## Rebuilding after data changes

1. Replace or update `data/att_0_1778303821_c3a907.csv` (or change `DATA_PATH` in `scripts/ipl_crunch/paths.py`).
2. Run `python3 build_ipl_analysis.py` from `scripts/`.
3. Commit, push to `main`, and refresh the live dashboard URL above.

## Submission artifacts

- **Report**: [ipl_crunch_analysis_report.md](reports/ipl_crunch_analysis_report.md)
- **Dashboard (local)**: `dashboard/index.html`
- **Dashboard (live)**: https://rohitjishtu.github.io/ipl-crunch-26/dashboard/index.html
- **Code**: `scripts/ipl_crunch/`
- **Charts**: inline SVG in dashboard + tables in report

## License / challenge

Built for IPL Crunch '26. See `Problem.md` for official challenge rules.
