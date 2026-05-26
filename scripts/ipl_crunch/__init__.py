"""Modular entry points for IPL Crunch analysis pipeline."""

from .aggregator import analyze
from .dashboard import write_dashboard
from .outputs import write_outputs
from .report import write_report

__all__ = ["analyze", "write_dashboard", "write_outputs", "write_report"]

