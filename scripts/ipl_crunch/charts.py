"""SVG chart renderers for dashboard output."""

from __future__ import annotations

import html

from .metrics import safe_div

# Muted palette — keeps charts supportive, not dominant.
_BAR_A = "#9eb8c4"
_BAR_B = "#d4c4ad"
_LINE_A = "#8aa3b8"
_LINE_B = "#c4a882"
_DOT_R = 2.5
_LINE_W = 2


def svg_grouped_bar_chart(
    labels: list[str],
    series_a: list[float],
    series_b: list[float],
    title: str,
    legend_a: str,
    legend_b: str,
    width: int = 620,
    height: int = 210,
) -> str:
    max_value = max(series_a + series_b) if (series_a or series_b) else 1
    left, right, top, bottom = 44, 16, 38, 34
    plot_w = width - left - right
    plot_h = height - top - bottom
    group_w = plot_w / max(len(labels), 1)
    parts = [
        f'<svg class="chart-svg chart-bars" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">',
        f'<text x="{left}" y="14" class="chart-title">{html.escape(title)}</text>',
        f'<rect x="{left}" y="22" width="8" height="8" rx="1" fill="{_BAR_A}"></rect>',
        f'<text x="{left + 12}" y="29" class="legend">{html.escape(legend_a)}</text>',
        f'<rect x="{left + 108}" y="22" width="8" height="8" rx="1" fill="{_BAR_B}"></rect>',
        f'<text x="{left + 120}" y="29" class="legend">{html.escape(legend_b)}</text>',
    ]
    for tick in range(5):
        value = max_value * tick / 4
        y = top + plot_h - safe_div(value, max_value) * plot_h
        parts.append(f'<line x1="{left}" x2="{width - right}" y1="{y:.1f}" y2="{y:.1f}" class="gridline"></line>')
        if tick % 2 == 0:
            parts.append(f'<text x="2" y="{y + 3:.1f}" class="axis-label">{value:.1f}</text>')
    for i, label in enumerate(labels):
        x = left + i * group_w + group_w * 0.2
        bar_w = group_w * 0.22
        a_h = safe_div(series_a[i], max_value) * plot_h
        b_h = safe_div(series_b[i], max_value) * plot_h
        parts.append(
            f'<rect x="{x:.1f}" y="{top + plot_h - a_h:.1f}" width="{bar_w:.1f}" height="{a_h:.1f}" '
            f'rx="2" fill="{_BAR_A}" opacity="0.88"></rect>'
        )
        parts.append(
            f'<rect x="{x + bar_w + 4:.1f}" y="{top + plot_h - b_h:.1f}" width="{bar_w:.1f}" height="{b_h:.1f}" '
            f'rx="2" fill="{_BAR_B}" opacity="0.88"></rect>'
        )
        parts.append(
            f'<text x="{left + i * group_w + group_w * 0.5:.1f}" y="{height - 8}" class="x-label">'
            f'{html.escape(label.replace(" Overs", ""))}</text>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def svg_line_chart(
    labels: list[str],
    series_a: list[float],
    series_b: list[float],
    title: str,
    legend_a: str,
    legend_b: str,
    width: int = 620,
    height: int = 210,
) -> str:
    left, right, top, bottom = 36, 12, 38, 32
    plot_w = width - left - right
    plot_h = height - top - bottom
    all_values = series_a + series_b + [50]
    low = max(0, min(all_values) - 8)
    high = min(100, max(all_values) + 8)
    if high - low < 20:
        high = min(100, low + 20)

    def point(index: int, value: float) -> tuple[float, float]:
        x = left + safe_div(index, max(len(labels) - 1, 1)) * plot_w
        y = top + (1 - safe_div(value - low, high - low)) * plot_h
        return x, y

    def path(values: list[float]) -> str:
        coords = [point(i, value) for i, value in enumerate(values)]
        return " ".join(("M" if i == 0 else "L") + f" {x:.1f} {y:.1f}" for i, (x, y) in enumerate(coords))

    ref_y = top + (1 - safe_div(50 - low, high - low)) * plot_h
    parts = [
        f'<svg class="chart-svg chart-lines" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">',
        f'<text x="{left}" y="14" class="chart-title">{html.escape(title)}</text>',
        f'<rect x="{left}" y="22" width="8" height="8" rx="1" fill="{_LINE_A}"></rect>',
        f'<text x="{left + 12}" y="29" class="legend">{html.escape(legend_a)}</text>',
        f'<rect x="{left + 118}" y="22" width="8" height="8" rx="1" fill="{_LINE_B}"></rect>',
        f'<text x="{left + 130}" y="29" class="legend">{html.escape(legend_b)}</text>',
        f'<line x1="{left}" x2="{width - right}" y1="{ref_y:.1f}" y2="{ref_y:.1f}" class="refline"></line>',
    ]
    for tick in range(4):
        value = low + (high - low) * tick / 3
        y = top + plot_h - safe_div(value - low, high - low) * plot_h
        parts.append(f'<line x1="{left}" x2="{width - right}" y1="{y:.1f}" y2="{y:.1f}" class="gridline"></line>')
        if tick % 2 == 0:
            parts.append(f'<text x="4" y="{y + 3:.1f}" class="axis-label">{value:.0f}%</text>')
    parts.append(f'<path d="{path(series_a)}" class="line-a"></path>')
    parts.append(f'<path d="{path(series_b)}" class="line-b"></path>')
    for i, label in enumerate(labels):
        x, y_a = point(i, series_a[i])
        _, y_b = point(i, series_b[i])
        if i % 3 == 0 or len(labels) <= 8:
            parts.append(f'<text x="{x:.1f}" y="{height - 6}" class="x-label">{html.escape(label)}</text>')
        parts.append(f'<circle cx="{x:.1f}" cy="{y_a:.1f}" r="{_DOT_R}" class="dot-a"></circle>')
        parts.append(f'<circle cx="{x:.1f}" cy="{y_b:.1f}" r="{_DOT_R}" class="dot-b"></circle>')
    parts.append("</svg>")
    return "\n".join(parts)
