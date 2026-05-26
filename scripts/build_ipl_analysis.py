#!/usr/bin/env python3
"""CLI entrypoint for the modular IPL Crunch pipeline."""

from ipl_crunch import analyze, write_dashboard, write_outputs, write_report


def main() -> None:
    results = analyze()
    write_report(results)
    write_dashboard(results)
    write_outputs(results)
    print("Wrote reports/ipl_crunch_analysis_report.md")
    print("Wrote dashboard/index.html")
    print("Wrote outputs/analysis_summary.json")
    vn = results["venue_normalization"]
    print(
        f"Venues: {vn['raw_venue_count']} raw labels -> "
        f"{vn['canonical_venue_count']} canonical ({len(vn['mappings'])} aliases mapped)"
    )
    tn = results["team_normalization"]
    print(
        f"Teams: {tn['raw_team_count']} raw labels -> "
        f"{tn['canonical_team_count']} canonical ({len(tn['mappings'])} aliases mapped)"
    )


if __name__ == "__main__":
    main()

