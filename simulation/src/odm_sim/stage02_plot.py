"""Dependency-free SVG plots for Stage 2."""

from __future__ import annotations

from dataclasses import replace
from html import escape
from pathlib import Path
from typing import Iterable

from .stage02 import Stage02Result, Stage02Scenario, force_speed_point


Series = tuple[str, list[float], str, str]


COLORS = ("#1565c0", "#ef6c00", "#00897b", "#6a1b9a", "#c62828")


def _bounds(values: Iterable[float], constant_span: float = 1.0) -> tuple[float, float]:
    numbers = list(values)
    low = min(numbers)
    high = max(numbers)
    if high == low:
        span = max(abs(high) * 0.2, constant_span)
        return low - span, high + span
    padding = 0.08 * (high - low)
    return low - padding, high + padding


def _points(
    x_values: list[float],
    y_values: list[float],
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
        f"{x + (x_value - x0) / (x1 - x0) * width:.3f},"
        f"{y + height - (y_value - y0) / (y1 - y0) * height:.3f}"
        for x_value, y_value in zip(x_values, y_values, strict=True)
    )


def _panel(
    parts: list[str],
    *,
    x: float,
    y: float,
    width: float,
    height: float,
    title: str,
    x_label: str,
    y_label: str,
    x_values: list[float],
    series: list[Series],
    constant_span: float = 1.0,
) -> None:
    plot_x = x + 78
    plot_y = y + 42
    plot_w = width - 100
    plot_h = height - 94
    x_bounds = (min(x_values), max(x_values))
    y_bounds = _bounds(
        [value for _, values, _, _ in series for value in values], constant_span
    )
    parts.append(
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
        'rx="10" fill="#ffffff" stroke="#d5dbe3"/>'
    )
    parts.append(
        f'<text x="{x + 18}" y="{y + 25}" class="panel-title">'
        f'{escape(title)}</text>'
    )
    for index in range(6):
        gx = plot_x + plot_w * index / 5
        gy = plot_y + plot_h * index / 5
        x_value = x_bounds[0] + (x_bounds[1] - x_bounds[0]) * index / 5
        y_value = y_bounds[1] - (y_bounds[1] - y_bounds[0]) * index / 5
        parts.append(
            f'<line x1="{gx:.2f}" y1="{plot_y:.2f}" x2="{gx:.2f}" '
            f'y2="{plot_y + plot_h:.2f}" class="grid"/>'
        )
        parts.append(
            f'<line x1="{plot_x:.2f}" y1="{gy:.2f}" '
            f'x2="{plot_x + plot_w:.2f}" y2="{gy:.2f}" class="grid"/>'
        )
        parts.append(
            f'<text x="{gx:.2f}" y="{plot_y + plot_h + 20:.2f}" '
            f'class="tick" text-anchor="middle">{x_value:.3g}</text>'
        )
        parts.append(
            f'<text x="{plot_x - 10:.2f}" y="{gy + 4:.2f}" '
            f'class="tick" text-anchor="end">{y_value:.3g}</text>'
        )
    parts.append(
        f'<rect x="{plot_x}" y="{plot_y}" width="{plot_w}" height="{plot_h}" '
        'fill="none" stroke="#52606d"/>'
    )
    parts.append(
        f'<text x="{plot_x + plot_w / 2:.2f}" y="{y + height - 10:.2f}" '
        f'class="axis" text-anchor="middle">{escape(x_label)}</text>'
    )
    parts.append(
        f'<text x="{x + 18:.2f}" y="{plot_y + plot_h / 2:.2f}" class="axis" '
        f'text-anchor="middle" transform="rotate(-90 {x + 18:.2f} '
        f'{plot_y + plot_h / 2:.2f})">{escape(y_label)}</text>'
    )
    legend_x = plot_x + 8
    legend_step = min(145.0, (plot_w - 16.0) / len(series))
    for index, (label, y_values, color, dash) in enumerate(series):
        dash_attribute = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(
            f'<polyline points="{_points(x_values, y_values, plot_x, plot_y, plot_w, plot_h, x_bounds, y_bounds)}" '
            f'fill="none" stroke="{color}" stroke-width="2.2"{dash_attribute}/>'
        )
        lx = legend_x + index * legend_step
        parts.append(
            f'<line x1="{lx}" y1="{plot_y + 13}" x2="{lx + 24}" '
            f'y2="{plot_y + 13}" stroke="{color}" stroke-width="2.2"'
            f'{dash_attribute}/>'
        )
        parts.append(
            f'<text x="{lx + 29}" y="{plot_y + 17}" class="legend">'
            f'{escape(label)}</text>'
        )


def _svg_start(title: str, subtitle: str, height: int) -> list[str]:
    return [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" '
        f'viewBox="0 0 1200 {height}">',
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
        f'<rect width="1200" height="{height}" fill="#f4f7fa"/>',
        f'<text x="42" y="38" class="title">{escape(title)}</text>',
        f'<text x="42" y="62" class="subtitle">{escape(subtitle)}</text>',
    ]


def write_stage02_time_history_svg(
    result: Stage02Result, path: str | Path
) -> None:
    samples = result.samples
    times = [row.time_s for row in samples]
    parts = _svg_start(
        "Stage 2 - primary ideal winch dynamics",
        f"Fixed-step RK4, dt = {result.dt_s:g} s; prescribed torque; upward motoring only.",
        1110,
    )
    panels = [
        (
            "Position: numerical vs analytic",
            "Position y (m)",
            [
                ("numeric", [row.position_m for row in samples], COLORS[0], ""),
                ("analytic", [row.analytic_position_m for row in samples], COLORS[1], "7 5"),
            ],
            1.0e-9,
        ),
        (
            "Velocity: numerical vs analytic",
            "Line/body speed (m/s)",
            [
                ("numeric", [row.velocity_m_per_s for row in samples], COLORS[0], ""),
                ("analytic", [row.analytic_velocity_m_per_s for row in samples], COLORS[1], "7 5"),
            ],
            1.0e-9,
        ),
        (
            "Drive, cable, and gravity forces",
            "Force (N)",
            [
                ("static", [row.static_drive_force_n for row in samples], COLORS[0], ""),
                ("gear out", [row.gearbox_output_force_n for row in samples], COLORS[1], ""),
                ("cable", [row.payload_line_tension_n for row in samples], COLORS[2], ""),
                ("weight", [row.weight_n for row in samples], COLORS[4], "7 5"),
            ],
            1.0,
        ),
        (
            "Motor speed implied by rigid kinematics",
            "Motor speed (rpm)",
            [("motor", [row.motor_speed_rpm for row in samples], COLORS[3], "")],
            1.0,
        ),
        (
            "Energy flow",
            "Energy/work (J)",
            [
                ("input", [row.motor_input_work_j for row in samples], COLORS[1], ""),
                ("loss", [row.gearbox_loss_j for row in samples], COLORS[4], ""),
                ("mechanical", [row.mechanical_energy_change_j for row in samples], COLORS[0], "7 5"),
            ],
            1.0e-9,
        ),
        (
            "Energy residual",
            "Input - loss - mechanical (J)",
            [("residual", [row.energy_residual_j for row in samples], COLORS[4], "")],
            1.0e-12,
        ),
    ]
    for index, (title, y_label, series, constant_span) in enumerate(panels):
        _panel(
            parts,
            x=34 + (index % 2) * 582,
            y=82 + (index // 2) * 335,
            width=552,
            height=315,
            title=title,
            x_label="Time t (s)",
            y_label=y_label,
            x_values=times,
            series=series,
            constant_span=constant_span,
        )
    parts.append("</svg>")
    Path(path).write_text("\n".join(parts) + "\n", encoding="utf-8")


def write_stage02_tradeoff_svg(
    scenario: Stage02Scenario, path: str | Path
) -> None:
    parameters = scenario.parameters
    ratios = [float(value) for value in range(1, 26)]
    radii = scenario.sweep_drum_radii_m
    force_series: list[Series] = []
    speed_series: list[Series] = []
    for index, radius in enumerate(radii):
        rows = [
            force_speed_point(parameters, gear_ratio=ratio, drum_radius_m=radius)
            for ratio in ratios
        ]
        label = f"r={radius * 1000:g} mm"
        force_series.append(
            (label, [row["drive_force_n"] for row in rows], COLORS[index], "")
        )
        speed_series.append(
            (label, [row["line_speed_m_per_s"] for row in rows], COLORS[index], "")
        )

    inertia_series: list[Series] = []
    inertia_values = (0.0, 0.0001, 0.0005)
    for index, motor_inertia in enumerate(inertia_values):
        effective_mass = [
            replace(
                parameters,
                gear_ratio=ratio,
                motor_inertia_kg_m2=motor_inertia,
            ).effective_mass_kg
            for ratio in ratios
        ]
        inertia_series.append(
            (
                f"Jm={motor_inertia:g} kg m2",
                effective_mass,
                COLORS[index],
                "",
            )
        )

    power_series: list[Series] = []
    for index, efficiency in enumerate(scenario.sweep_efficiencies):
        rows = [
            force_speed_point(
                parameters, gear_ratio=ratio, efficiency=efficiency
            )
            for ratio in ratios
        ]
        power_series.append(
            (
                f"eta={efficiency:g}",
                [row["output_power_w"] for row in rows],
                COLORS[index],
                "",
            )
        )

    parts = _svg_start(
        "Stage 2 - ideal winch tradeoffs",
        "Synthetic 1.2 N m torque and 6500 rpm reference; no motor electrical or speed-limit model.",
        780,
    )
    panels = [
        ("Torque multiplication", "Drive force (N)", force_series),
        ("Speed reduction", "Line speed (m/s)", speed_series),
        ("Inertia reflected through N squared", "Effective mass (kg)", inertia_series),
        ("Power identity across ratio", "Available output power (W)", power_series),
    ]
    for index, (title, y_label, series) in enumerate(panels):
        _panel(
            parts,
            x=34 + (index % 2) * 582,
            y=82 + (index // 2) * 335,
            width=552,
            height=315,
            title=title,
            x_label="Gear ratio N = motor speed / drum speed",
            y_label=y_label,
            x_values=ratios,
            series=series,
        )
    parts.append("</svg>")
    Path(path).write_text("\n".join(parts) + "\n", encoding="utf-8")
