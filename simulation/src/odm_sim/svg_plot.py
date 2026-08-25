"""Small dependency-free SVG plotter for Stage 1 result inspection."""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Iterable

from .stage01 import SimulationResult


Series = tuple[str, list[float], str, str]


def _bounds(values: Iterable[float], constant_span: float = 1.0) -> tuple[float, float]:
    values_list = list(values)
    low = min(values_list)
    high = max(values_list)
    if high == low:
        span = max(abs(high) * 0.2, constant_span)
        return low - span, high + span
    padding = 0.08 * (high - low)
    return low - padding, high + padding


def _points(
    times: list[float],
    values: list[float],
    x: float,
    y: float,
    width: float,
    height: float,
    x_bounds: tuple[float, float],
    y_bounds: tuple[float, float],
) -> str:
    x0, x1 = x_bounds
    y0, y1 = y_bounds
    return " ".join(
        f"{x + (time - x0) / (x1 - x0) * width:.3f},"
        f"{y + height - (value - y0) / (y1 - y0) * height:.3f}"
        for time, value in zip(times, values, strict=True)
    )


def _panel(
    parts: list[str],
    *,
    x: float,
    y: float,
    width: float,
    height: float,
    title: str,
    y_label: str,
    times: list[float],
    series: list[Series],
    constant_span: float = 1.0,
) -> None:
    plot_x = x + 72
    plot_y = y + 42
    plot_w = width - 92
    plot_h = height - 92
    x_bounds = (min(times), max(times))
    all_values = [value for _, values, _, _ in series for value in values]
    y_bounds = _bounds(all_values, constant_span=constant_span)

    parts.append(
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
        'rx="10" fill="#ffffff" stroke="#d5dbe3"/>'
    )
    parts.append(
        f'<text x="{x + 18}" y="{y + 25}" class="panel-title">{escape(title)}</text>'
    )

    for index in range(6):
        gx = plot_x + plot_w * index / 5
        gy = plot_y + plot_h * index / 5
        time_value = x_bounds[0] + (x_bounds[1] - x_bounds[0]) * index / 5
        value = y_bounds[1] - (y_bounds[1] - y_bounds[0]) * index / 5
        parts.append(
            f'<line x1="{gx:.2f}" y1="{plot_y:.2f}" x2="{gx:.2f}" '
            f'y2="{plot_y + plot_h:.2f}" class="grid"/>'
        )
        parts.append(
            f'<line x1="{plot_x:.2f}" y1="{gy:.2f}" x2="{plot_x + plot_w:.2f}" '
            f'y2="{gy:.2f}" class="grid"/>'
        )
        parts.append(
            f'<text x="{gx:.2f}" y="{plot_y + plot_h + 20:.2f}" '
            f'class="tick" text-anchor="middle">{time_value:.2f}</text>'
        )
        parts.append(
            f'<text x="{plot_x - 10:.2f}" y="{gy + 4:.2f}" '
            f'class="tick" text-anchor="end">{value:.3g}</text>'
        )

    parts.append(
        f'<rect x="{plot_x}" y="{plot_y}" width="{plot_w}" height="{plot_h}" '
        'fill="none" stroke="#52606d"/>'
    )
    parts.append(
        f'<text x="{plot_x + plot_w / 2:.2f}" y="{y + height - 10:.2f}" '
        'class="axis" text-anchor="middle">Time t (s)</text>'
    )
    parts.append(
        f'<text x="{x + 17:.2f}" y="{plot_y + plot_h / 2:.2f}" class="axis" '
        f'text-anchor="middle" transform="rotate(-90 {x + 17:.2f} '
        f'{plot_y + plot_h / 2:.2f})">{escape(y_label)}</text>'
    )

    legend_x = plot_x + 8
    legend_step = min(135.0, (plot_w - 16.0) / len(series))
    for index, (label, values, color, dash) in enumerate(series):
        polyline = _points(
            times, values, plot_x, plot_y, plot_w, plot_h, x_bounds, y_bounds
        )
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(
            f'<polyline points="{polyline}" fill="none" stroke="{color}" '
            f'stroke-width="2.2"{dash_attr}/>'
        )
        lx = legend_x + index * legend_step
        parts.append(
            f'<line x1="{lx}" y1="{plot_y + 13}" x2="{lx + 24}" '
            f'y2="{plot_y + 13}" stroke="{color}" stroke-width="2.2"{dash_attr}/>'
        )
        parts.append(
            f'<text x="{lx + 29}" y="{plot_y + 17}" class="legend">'
            f'{escape(label)}</text>'
        )


def write_stage01_svg(result: SimulationResult, path: str | Path) -> None:
    """Write a six-panel, unit-labelled SVG for one Stage 1 case."""

    samples = result.samples
    times = [row.time_s for row in samples]
    position = [row.position_m for row in samples]
    analytic_position = [row.analytic_position_m for row in samples]
    velocity = [row.velocity_m_per_s for row in samples]
    analytic_velocity = [row.analytic_velocity_m_per_s for row in samples]
    acceleration = [row.acceleration_m_per_s2 for row in samples]
    tension = [row.tension_n for row in samples]
    gravity = [row.gravitational_force_n for row in samples]
    kinetic = [row.kinetic_energy_j for row in samples]
    potential = [row.potential_energy_j for row in samples]
    mechanical = [row.mechanical_energy_change_j for row in samples]
    work = [row.cable_work_j for row in samples]
    residual = [row.energy_residual_j for row in samples]

    width = 1200
    height = 1110
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">',
        """<style>
          text { font-family: Inter, Segoe UI, Arial, sans-serif; fill: #1f2933; }
          .title { font-size: 25px; font-weight: 700; }
          .subtitle { font-size: 14px; fill: #52606d; }
          .panel-title { font-size: 16px; font-weight: 650; }
          .axis { font-size: 12px; fill: #334e68; }
          .tick { font-size: 10px; fill: #627d98; }
          .legend { font-size: 10px; fill: #334e68; }
          .grid { stroke: #e8edf2; stroke-width: 1; }
        </style>""",
        '<rect width="1200" height="1110" fill="#f4f7fa"/>',
        f'<text x="42" y="38" class="title">Stage 1 — {escape(result.case_name)}</text>',
        f'<text x="42" y="62" class="subtitle">Fixed-step RK4, Δt = '
        f'{result.dt_s:g} s; +y upward; cable tension is non-negative.'
        f'{" Values near 1e-15 are floating-point roundoff." if result.case_name == "equilibrium" else ""}'
        '</text>',
    ]

    panels = [
        (
            "Position: numerical vs analytic",
            "Position y (m)",
            [("numeric", position, "#1565c0", ""), ("analytic", analytic_position, "#ef6c00", "7 5")],
            1.0e-9,
        ),
        (
            "Velocity: numerical vs analytic",
            "Velocity v (m/s)",
            [("numeric", velocity, "#1565c0", ""), ("analytic", analytic_velocity, "#ef6c00", "7 5")],
            1.0e-9,
        ),
        (
            "Acceleration",
            "Acceleration a (m/s²)",
            [("a", acceleration, "#6a1b9a", "")],
            1.0,
        ),
        (
            "Signed forces",
            "Force (N)",
            [("tension", tension, "#00897b", ""), ("gravity", gravity, "#c62828", "")],
            1.0,
        ),
        (
            "Energy and cable work",
            "Energy/work (J)",
            [
                ("kinetic", kinetic, "#6a1b9a", ""),
                ("potential", potential, "#2e7d32", ""),
                ("Δmechanical", mechanical, "#1565c0", ""),
                ("cable work", work, "#ef6c00", "7 5"),
            ],
            1.0e-9,
        ),
        (
            "Work–energy residual",
            "Wcable − ΔEmech (J)",
            [("residual", residual, "#c62828", "")],
            1.0e-12,
        ),
    ]

    panel_width = 552
    panel_height = 315
    for index, (title, y_label, series, constant_span) in enumerate(panels):
        column = index % 2
        row = index // 2
        _panel(
            parts,
            x=34 + column * 582,
            y=82 + row * 335,
            width=panel_width,
            height=panel_height,
            title=title,
            y_label=y_label,
            times=times,
            series=series,
            constant_span=constant_span,
        )
    parts.append("</svg>")
    Path(path).write_text("\n".join(parts) + "\n", encoding="utf-8")
