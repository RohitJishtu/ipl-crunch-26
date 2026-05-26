"""Project path constants for IPL Crunch pipeline."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "att_0_1778303821_c3a907.csv"
REPORTS_DIR = ROOT / "reports"
DASHBOARD_DIR = ROOT / "dashboard"
OUTPUTS_DIR = ROOT / "outputs"

