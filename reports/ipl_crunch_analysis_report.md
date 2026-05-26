# IPL Crunch '26 Analysis Report

## Dataset

- Source file: `data/att_0_1778303821_c3a907.csv`
- Rows: 289,673 ball-by-ball records
- Matches: 1,218
- Seasons: 19 (2007/08 to 2026)
- Columns: `match_id`, `date`, `season`, `event`, `venue`, `city`, `team1`, `team2`, `toss_winner`, `toss_decision`, `winner`, `win_by_runs`, `win_by_wickets`, `player_of_match`, `innings`, `batting_team`, `over`, `ball`, `batter`, `bowler`, `non_striker`, `runs_batter`, `runs_extras`, `runs_total`, `extras_wides`, `extras_noballs`, `extras_byes`, `extras_legbyes`, `wicket_kind`, `wicket_player_out`
- Venues: 59 raw labels consolidated to **42** canonical stadium names (see `outputs/venue_aliases.csv`).
- Teams: 21 raw franchise labels consolidated to **17** canonical teams (see `outputs/team_aliases.csv`).

## Question Strategy

1. **Do teams that win the toss actually win more matches?** Use one row per `match_id`, compare `toss_winner` with `winner`, and segment by `toss_decision`.
2. **Which phase impacts victory most?** Classify `over` into Powerplay (0-5), Middle Overs (6-14), and Death Overs (15+), then compare run rate and wickets for winner innings vs loser innings.
3. **Who are the top batters and bowlers?** Aggregate `runs_batter`, legal balls, boundaries, dismissals, bowler wickets, and bowler runs conceded across seasons.
4. **What hidden pattern is visible?** Use venue and chase/bat-first splits to identify conditions where match outcome patterns are unusually strong.

## Executive Findings

- Toss winners won **50.5%** of decided matches (615 of 1,218).
- Chasing sides won **53.0%** of decided matches, while defending sides won **44.9%**.
- The toss itself is almost neutral at 50.5%, but the decision after winning it matters: field-first toss winners won 53.7% versus 44.3% for bat-first toss winners. Separately, Death Overs has the biggest winner-loser run-rate gap (1.92 RPO).
- Top MVP by composite rating: **AB de Villiers** (25 MOM awards, 96.0% in winning teams).

## Toss Decision

| Toss decision | Matches | Toss winner wins | Win rate % |
| --- | --- | --- | --- |
| bat | 415 | 184 | 44.34 |
| field | 803 | 431 | 53.67 |

## Phase Impact

| Phase | Winner RR | Loser RR | RR gap | Winner wickets/inn | Loser wickets/inn |
| --- | --- | --- | --- | --- | --- |
| Powerplay | 8.55 | 7.57 | 0.99 | 1.09 | 1.81 |
| Middle Overs | 8.43 | 7.44 | 0.99 | 1.83 | 2.76 |
| Death Overs | 11.09 | 9.17 | 1.92 | 1.58 | 2.76 |

## Top Batters By Runs

| Player | Runs | Balls | SR | Avg | 4s | 6s | Matches |
| --- | --- | --- | --- | --- | --- | --- | --- |
| V Kohli | 9,050 | 6,734 | 134.39 | 40.40 | 816 | 307 | 268 |
| RG Sharma | 7,269 | 5,443 | 133.55 | 30.41 | 659 | 318 | 271 |
| S Dhawan | 6,769 | 5,304 | 127.62 | 36.39 | 768 | 153 | 221 |
| DA Warner | 6,567 | 4,680 | 140.32 | 41.56 | 663 | 236 | 184 |
| KL Rahul | 5,680 | 4,081 | 139.18 | 46.94 | 497 | 232 | 145 |
| SK Raina | 5,536 | 4,025 | 137.54 | 34.17 | 506 | 204 | 200 |
| MS Dhoni | 5,439 | 3,935 | 138.22 | 39.13 | 375 | 264 | 241 |
| AM Rahane | 5,237 | 4,177 | 125.38 | 31.17 | 527 | 134 | 192 |
| AB de Villiers | 5,181 | 3,400 | 152.38 | 42.47 | 414 | 253 | 170 |
| SV Samson | 5,106 | 3,606 | 141.60 | 33.16 | 421 | 240 | 181 |

## Top Bowlers By Wickets

| Player | Wickets | Overs | Runs conceded | Economy | Bowling SR | Matches |
| --- | --- | --- | --- | --- | --- | --- |
| YS Chahal | 229 | 661.83 | 5,318 | 8.04 | 17.34 | 181 |
| B Kumar | 215 | 738.67 | 5,676 | 7.68 | 20.61 | 199 |
| SP Narine | 203 | 756.67 | 5,145 | 6.80 | 22.36 | 195 |
| PP Chawla | 192 | 641.67 | 5,108 | 7.96 | 20.05 | 191 |
| JJ Bumrah | 189 | 596.83 | 4,388 | 7.35 | 18.95 | 155 |
| R Ashwin | 187 | 785.00 | 5,652 | 7.20 | 25.19 | 217 |
| DJ Bravo | 183 | 520.00 | 4,360 | 8.38 | 17.05 | 158 |
| RA Jadeja | 177 | 698.00 | 5,358 | 7.68 | 23.66 | 233 |
| A Mishra | 174 | 561.83 | 4,145 | 7.38 | 19.37 | 162 |
| SL Malinga | 170 | 471.17 | 3,366 | 7.14 | 16.63 | 122 |

## Player of the Match Leaders

| Player | MOM awards | MOM in wins | Win-team % | MVP rating |
| --- | --- | --- | --- | --- |
| AB de Villiers | 25 | 24 | 96.00 | 86.58 |
| CH Gayle | 22 | 22 | 100.00 | 80.58 |
| RG Sharma | 21 | 21 | 100.00 | 78.28 |
| V Kohli | 20 | 18 | 90.00 | 72.62 |
| MS Dhoni | 18 | 18 | 100.00 | 71.38 |
| DA Warner | 18 | 18 | 100.00 | 71.38 |
| RA Jadeja | 17 | 17 | 100.00 | 69.08 |
| SP Narine | 17 | 16 | 94.12 | 67.91 |
| SR Watson | 16 | 16 | 100.00 | 66.79 |
| AD Russell | 16 | 16 | 100.00 | 66.79 |

## Venue Chase Pattern

Venues with at least 15 decided matches and the highest chase win rate:

| Venue | Matches | Chase win % |
| --- | --- | --- |
| Sawai Mansingh Stadium | 66 | 65.15 |
| Sharjah Cricket Stadium | 28 | 64.29 |
| Punjab Cricket Association Stadium, Mohali | 46 | 56.52 |
| Sheikh Zayed Stadium | 29 | 55.17 |
| Wankhede Stadium | 131 | 54.96 |
| Eden Gardens | 104 | 54.81 |
| Dr DY Patil Sports Academy, Mumbai | 37 | 54.05 |
| M Chinnaswamy Stadium | 104 | 53.85 |
| Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium, Lucknow | 26 | 53.85 |
| Punjab Cricket Association IS Bindra Stadium | 15 | 53.33 |

## Venue name normalization

Duplicate stadium labels in the source data are merged automatically using string similarity.

| Raw label | Canonical name | City |
| --- | --- | --- |
| Arun Jaitley Stadium | Arun Jaitley Stadium, Delhi | Delhi |
| Brabourne Stadium | Brabourne Stadium, Mumbai | Mumbai |
| Dr DY Patil Sports Academy | Dr DY Patil Sports Academy, Mumbai | Mumbai |
| Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium, Visakhapatnam | Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium | Visakhapatnam |
| Eden Gardens, Kolkata | Eden Gardens | Kolkata |
| Himachal Pradesh Cricket Association Stadium, Dharamsala | Himachal Pradesh Cricket Association Stadium | Dharamsala |
| M Chinnaswamy Stadium, Bengaluru | M Chinnaswamy Stadium | Bengaluru |
| M.Chinnaswamy Stadium | M Chinnaswamy Stadium | Bengaluru |
| MA Chidambaram Stadium | MA Chidambaram Stadium, Chepauk | Chennai |
| MA Chidambaram Stadium, Chepauk, Chennai | MA Chidambaram Stadium, Chepauk | Chennai |
| Maharashtra Cricket Association Stadium, Pune | Maharashtra Cricket Association Stadium | Pune |
| Punjab Cricket Association IS Bindra Stadium, Mohali | Punjab Cricket Association Stadium, Mohali | Chandigarh |
| Punjab Cricket Association IS Bindra Stadium, Mohali, Chandigarh | Punjab Cricket Association IS Bindra Stadium | Chandigarh |
| Rajiv Gandhi International Stadium | Rajiv Gandhi International Stadium, Uppal | Hyderabad |
| Rajiv Gandhi International Stadium, Uppal, Hyderabad | Rajiv Gandhi International Stadium, Uppal | Hyderabad |
| Sawai Mansingh Stadium, Jaipur | Sawai Mansingh Stadium | Jaipur |
| Wankhede Stadium, Mumbai | Wankhede Stadium | Mumbai |

## Team name normalization

Franchise renames and spelling variants are merged to a single canonical label per team.

| Raw label | Canonical name |
| --- | --- |
| Delhi Daredevils | Delhi Capitals |
| Kings XI Punjab | Punjab Kings |
| Rising Pune Supergiant | Rising Pune Supergiants |
| Royal Challengers Bangalore | Royal Challengers Bengaluru |

## Notes

- Legal balls exclude wides and no-balls for run-rate, batting strike-rate, and bowling economy calculations.
- Bowler runs conceded exclude byes and leg byes.
- Bowler wickets exclude run outs, retirements, and obstructing the field.
