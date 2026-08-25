"""Dependency-free SVG plots for the Stage 3 electrical model."""

from __future__ import annotations

from pathlib import Path

from .stage02_plot import COLORS, _panel, _svg_start
from .stage03 import Stage03Result


def write_stage03_time_history_svg(
    primary: Stage03Result,
    voltage_case: Stage03Result,
    path: str | Path,
) -> None:
    """Write the primary electrical/mechanical history and limit case."""

    p = primary.samples
    v = voltage_case.samples
    pt = [row.time_s for row in p]
    vt = [row.time_s for row in v]
    parts = _svg_start(
        "Stage 3 - battery, inverter, motor, and winch",
        "Averaged positive-motoring model; the second case deliberately reaches the voltage ceiling.",
        1110,
    )
    panels = [
        (
            "Primary case: motion",
            "Position / speed",
            pt,
            [
                ("position (m)", [row.position_m for row in p], COLORS[0], ""),
                ("speed (m/s)", [row.velocity_m_per_s for row in p], COLORS[1], ""),
            ],
        ),
        (
            "Primary case: electrical demand",
            "Current (A)",
            pt,
            [
                ("motor", [row.motor_current_a for row in p], COLORS[0], ""),
                ("battery", [row.battery_current_a for row in p], COLORS[2], ""),
            ],
        ),
        (
            "Primary case: voltage budget",
            "Voltage (V)",
            pt,
            [
                ("bus", [row.bus_voltage_v for row in p], COLORS[2], ""),
                ("requested", [row.desired_motor_voltage_v for row in p], COLORS[1], ""),
                ("applied", [row.applied_motor_voltage_v for row in p], COLORS[0], "7 5"),
                ("back EMF", [row.back_emf_v for row in p], COLORS[3], ""),
            ],
        ),
        (
            "Primary case: force path",
            "Force (N)",
            pt,
            [
                ("static map", [row.static_drive_force_n for row in p], COLORS[0], ""),
                ("gear out", [row.gearbox_output_force_n for row in p], COLORS[1], ""),
                ("line", [row.payload_line_tension_n for row in p], COLORS[2], ""),
            ],
        ),
        (
            "Voltage-ceiling case",
            "Voltage (V)",
            vt,
            [
                ("bus", [row.bus_voltage_v for row in v], COLORS[2], ""),
                ("requested", [row.desired_motor_voltage_v for row in v], COLORS[4], ""),
                ("applied", [row.applied_motor_voltage_v for row in v], COLORS[0], "7 5"),
            ],
        ),
        (
            "Cumulative energy audit",
            "Energy (J)",
            vt,
            [
                ("battery", [row.battery_chemical_energy_j for row in v], COLORS[1], ""),
                ("stored", [row.total_stored_energy_change_j for row in v], COLORS[0], ""),
                (
                    "losses",
                    [
                        row.battery_internal_loss_j
                        + row.esc_loss_j
                        + row.motor_internal_loss_j
                        + row.gearbox_loss_j
                        for row in v
                    ],
                    COLORS[4],
                    "",
                ),
            ],
        ),
    ]
    for index, (title, y_label, times, series) in enumerate(panels):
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
            constant_span=1.0,
        )
    parts.append("</svg>")
    Path(path).write_text("\n".join(parts) + "\n", encoding="utf-8")


def write_stage03_envelope_svg(
    rows: list[dict[str, float | str | bool]], path: str | Path
) -> None:
    """Write the steady torque/force/current envelope versus motor speed."""

    speeds = [float(row["motor_speed_rpm"]) for row in rows]
    parts = _svg_start(
        "Stage 3 - provisional steady electrical envelope",
        "Synthetic 12S battery and candidate ESC assumptions; not a hardware operating limit.",
        775,
    )
    panels = [
        (
            "Available current and torque",
            "Current (A) / torque (N m)",
            [
                ("current", [float(row["available_motor_current_a"]) for row in rows], COLORS[0], ""),
                ("torque", [float(row["available_motor_torque_n_m"]) for row in rows], COLORS[1], ""),
            ],
        ),
        (
            "Available static line force",
            "Force (N)",
            [("line force", [float(row["static_line_force_n"]) for row in rows], COLORS[2], "")],
        ),
        (
            "Motor voltage required and bus voltage",
            "Voltage (V)",
            [
                ("motor required", [float(row["required_motor_voltage_v"]) for row in rows], COLORS[1], ""),
                ("battery bus", [float(row["bus_voltage_v"]) for row in rows], COLORS[0], "7 5"),
            ],
        ),
        (
            "Battery current",
            "Current (A)",
            [("battery", [float(row["battery_current_a"]) for row in rows], COLORS[3], "")],
        ),
    ]
    for index, (title, y_label, series) in enumerate(panels):
        _panel(
            parts,
            x=34 + (index % 2) * 582,
            y=82 + (index // 2) * 335,
            width=552,
            height=315,
            title=title,
            x_label="Motor speed (rpm)",
            y_label=y_label,
            x_values=speeds,
            series=series,
            constant_span=1.0,
        )
    parts.append("</svg>")
    Path(path).write_text("\n".join(parts) + "\n", encoding="utf-8")
