"""Track A4: dual launch command, interlock, recovery and I1 authorization model."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

from .integration_i1 import Result as I1Result
from .integration_i1 import load_i1_scenario, simulate_case as simulate_i1_case


class AnchorA4Error(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AnchorA4Error(f"invalid measurement {key!r}") from exc
    if actual != unit or not math.isfinite(value):
        raise AnchorA4Error(f"{key!r} must be finite and use {unit!r}")
    return value


@dataclass(frozen=True)
class Case:
    name: str
    left_outcome: str
    right_outcome: str
    left_trigger_press_s: float
    right_trigger_press_s: float
    rewind_request_times_s: tuple[float, ...]
    trigger_held_at_arm: bool
    remote_loss_s: float | None
    reset_request_s: float | None
    physical_reset_confirm_s: float | None
    rearm_time_s: float | None
    retry_trigger_press_s: float | None


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    a2_summary_path: Path
    a3_summary_path: Path
    i1_scenario_path: Path
    a2_flight_duration_s: float
    a3_capture_duration_s: float
    a3_paid_length_m: float
    a3_free_slack_m: float
    a3_endpoint_chord_m: float
    controller_period_s: float
    output_interval_s: float
    duration_s: float
    arm_hold_s: float
    trigger_hold_s: float
    actuation_delay_s: float
    misfire_timeout_s: float
    rewind_hold_s: float
    heartbeat_timeout_s: float
    failed_output_stop_s: float
    partial_detection_s: float
    snag_detection_s: float
    premature_contact_s: float
    i1_result: I1Result
    cases: tuple[Case, ...]


@dataclass(frozen=True)
class Sample:
    time_s: float
    global_state: str
    system_fault: str
    heartbeat_valid: bool
    master_enable: bool
    left_trigger_command: bool
    right_trigger_command: bool
    rewind_command: bool
    left_state: str
    right_state: str
    left_attempt: int
    right_attempt: int
    left_paid_length_m: float
    right_paid_length_m: float
    left_output_stopped: bool
    right_output_stopped: bool
    left_receiver_qualified: bool
    right_receiver_qualified: bool
    rewind_denied_count: int
    retraction_started: bool
    i1_elapsed_s: float
    payload_height_m: float
    line_tension_each_n: float
    phase_current_each_a: float
    battery_current_a: float
    bus_voltage_v: float


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[Sample, ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, float | bool | str]


@dataclass
class _Channel:
    side: str
    outcome_spec: str
    state: str = "SAFE"
    attempt: int = 0
    trigger_processed: bool = False
    retry_processed: bool = False
    authorize_time: float | None = None
    force_time: float | None = None
    contact_time: float | None = None
    ready_time: float | None = None
    brake_complete_time: float | None = None
    paid_length_m: float = 0.45693456
    output_stopped: bool = True
    qualified: bool = False

    def outcome(self) -> str:
        if self.outcome_spec == "misfire_then_capture":
            return "misfire" if self.attempt == 0 else "capture"
        return self.outcome_spec


def load_anchor_a4_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    sim_root = source.parent.parent
    dep, ctl = data["dependencies"], data["control"]
    a2_path = (sim_root / dep["anchor_a2_summary"]).resolve()
    a3_path = (sim_root / dep["anchor_a3_summary"]).resolve()
    i1_path = (sim_root / dep["integration_i1_scenario"]).resolve()
    a2 = json.loads(a2_path.read_text(encoding="utf-8"))["cases"][dep["anchor_a2_case"]]
    a3 = json.loads(a3_path.read_text(encoding="utf-8"))["cases"][dep["anchor_a3_case"]]
    if a2["terminal_state"] != "TARGET_INTERSECTION_NO_CAPTURE_MODEL":
        raise AnchorA4Error("approved A2 target-intersection timing is required")
    if a3["terminal_state"] != "READY_FOR_I1_HANDOFF":
        raise AnchorA4Error("approved A3 I1 handoff is required")
    i1_scenario = load_i1_scenario(i1_path)
    i1_case = next(row for row in i1_scenario.cases if row.name == dep["integration_i1_case"])
    i1_result = simulate_i1_case(i1_scenario, i1_case)
    cases = tuple(Case(
        name=name, left_outcome=str(row["left_outcome"]), right_outcome=str(row["right_outcome"]),
        left_trigger_press_s=float(row["left_trigger_press_s"]),
        right_trigger_press_s=float(row["right_trigger_press_s"]),
        rewind_request_times_s=tuple(float(v) for v in row.get("rewind_request_times_s", [])),
        trigger_held_at_arm=bool(row.get("trigger_held_at_arm", False)),
        remote_loss_s=None if row.get("remote_loss_s") is None else float(row["remote_loss_s"]),
        reset_request_s=None if row.get("reset_request_s") is None else float(row["reset_request_s"]),
        physical_reset_confirm_s=None if row.get("physical_reset_confirm_s") is None else float(row["physical_reset_confirm_s"]),
        rearm_time_s=None if row.get("rearm_time_s") is None else float(row["rearm_time_s"]),
        retry_trigger_press_s=None if row.get("retry_trigger_press_s") is None else float(row["retry_trigger_press_s"]),
    ) for name, row in data["cases"].items())
    valid_outcomes = {"capture", "misfire_then_capture", "partial_launch", "snag", "premature_contact", "no_capture", "capture_sensor_stuck_true"}
    if any(case.left_outcome not in valid_outcomes or case.right_outcome not in valid_outcomes for case in cases):
        raise AnchorA4Error("unsupported A4 outcome class")
    result = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        a2_summary_path=a2_path, a3_summary_path=a3_path, i1_scenario_path=i1_path,
        a2_flight_duration_s=float(a2["terminal_time_s"]),
        a3_capture_duration_s=float(a3["terminal_time_s"]),
        a3_paid_length_m=float(a3["handoff_deployed_tether_length_m"]),
        a3_free_slack_m=float(a3["handoff_free_slack_m"]),
        a3_endpoint_chord_m=float(a3["handoff_endpoint_chord_length_m"]),
        controller_period_s=_m(ctl, "controller_period", "s"),
        output_interval_s=_m(ctl, "output_interval", "s"),
        duration_s=_m(ctl, "duration", "s"), arm_hold_s=_m(ctl, "arm_stable_hold", "s"),
        trigger_hold_s=_m(ctl, "trigger_deliberate_hold", "s"),
        actuation_delay_s=_m(ctl, "launcher_actuation_delay", "s"),
        misfire_timeout_s=_m(ctl, "misfire_detection_timeout", "s"),
        rewind_hold_s=_m(ctl, "rewind_deliberate_hold", "s"),
        heartbeat_timeout_s=_m(ctl, "remote_heartbeat_timeout", "s"),
        failed_output_stop_s=_m(ctl, "failed_shot_output_stop_time", "s"),
        partial_detection_s=_m(ctl, "partial_launch_detection_after_force", "s"),
        snag_detection_s=_m(ctl, "snag_detection_after_force", "s"),
        premature_contact_s=_m(ctl, "premature_contact_after_force", "s"),
        i1_result=i1_result, cases=cases,
    )
    if abs(result.output_interval_s / result.controller_period_s - round(result.output_interval_s / result.controller_period_s)) > 1e-9:
        raise AnchorA4Error("controller period must divide output interval")
    if abs(result.a3_paid_length_m - result.a3_endpoint_chord_m - result.a3_free_slack_m) > 1e-6:
        raise AnchorA4Error("A3 paid length, chord and slack do not close")
    return result


def _event(events: list[dict[str, float | str]], name: str, time_s: float, side: str = "system") -> None:
    events.append({"event": name, "time_s": time_s, "side": side})


def _trigger_active(case: Case, side: str, t: float, trigger_hold_s: float) -> bool:
    first = case.left_trigger_press_s if side == "left" else case.right_trigger_press_s
    if case.trigger_held_at_arm and side == "left":
        return True
    if first <= t < first + trigger_hold_s + 0.100:
        return True
    return side == "left" and case.retry_trigger_press_s is not None and case.retry_trigger_press_s <= t < case.retry_trigger_press_s + trigger_hold_s + 0.100


def _i1_at(result: I1Result, elapsed: float):
    if elapsed <= 0.0:
        return result.samples[0]
    index = min(round(elapsed / (result.samples[1].time_s - result.samples[0].time_s)), len(result.samples) - 1)
    return result.samples[index]


def _advance_channel(s: Scenario, ch: _Channel, t: float, events: list[dict[str, float | str]]) -> None:
    outcome = ch.outcome()
    if ch.state == "TRIGGER_VALIDATING" and ch.authorize_time is not None and t >= ch.authorize_time - 1e-12:
        ch.state = "LAUNCH_AUTHORIZED"
        ch.force_time = ch.authorize_time + s.actuation_delay_s
        _event(events, "trigger_authorized", t, ch.side)
    if ch.state == "LAUNCH_AUTHORIZED" and ch.force_time is not None and t >= ch.force_time - 1e-12:
        ch.state = "LAUNCHING" if outcome == "misfire" else "FREE_FLIGHT"
        ch.output_stopped = outcome == "misfire"
        _event(events, "physical_launch_command", t, ch.side)
        if outcome != "misfire":
            _event(events, "muzzle_exit_detected", t, ch.side)
            ch.contact_time = ch.force_time + s.a2_flight_duration_s
    if ch.state == "LAUNCHING" and outcome == "misfire" and ch.force_time is not None and t >= ch.force_time + s.misfire_timeout_s - 1e-12:
        ch.state = "MISFIRE_LATCHED"
        _event(events, "fault_MISFIRE_NO_MUZZLE_EXIT", t, ch.side)
    if ch.state == "FREE_FLIGHT" and ch.force_time is not None:
        elapsed = t - ch.force_time
        fraction = min(max(elapsed / max(s.a2_flight_duration_s, 1e-9), 0.0), 1.0)
        ch.paid_length_m = 0.45693456 + fraction * (s.a3_endpoint_chord_m - 0.45693456)
        failure_time: float | None = None
        failure_event = ""
        if outcome == "snag":
            failure_time, failure_event = ch.force_time + s.snag_detection_s, "fault_TETHER_SNAG_DETECTED"
        elif outcome == "premature_contact":
            failure_time, failure_event = ch.force_time + s.premature_contact_s, "fault_PREMATURE_CONTACT"
        elif outcome == "partial_launch":
            failure_time, failure_event = ch.force_time + s.partial_detection_s, "fault_PARTIAL_LAUNCH"
        if failure_time is not None and t >= failure_time - 1e-12:
            ch.state = "OUTPUT_BRAKING"
            ch.brake_complete_time = t + s.failed_output_stop_s
            ch.paid_length_m = min(ch.paid_length_m, 4.5)
            _event(events, failure_event, t, ch.side)
        elif ch.contact_time is not None and t >= ch.contact_time - 1e-12:
            if outcome == "capture":
                ch.state = "CAPTURE_PROCESSING"
                ch.ready_time = ch.contact_time + s.a3_capture_duration_s
                _event(events, "target_contact", t, ch.side)
            elif outcome == "capture_sensor_stuck_true":
                ch.state = "OUTPUT_BRAKING"
                ch.brake_complete_time = t + s.failed_output_stop_s
                _event(events, "fault_CAPTURE_SENSOR_DISAGREEMENT", t, ch.side)
            else:
                ch.state = "OUTPUT_BRAKING"
                ch.brake_complete_time = t + s.failed_output_stop_s
                _event(events, "target_contact_no_capture", t, ch.side)
    if ch.state == "CAPTURE_PROCESSING" and ch.ready_time is not None:
        progress = min(max((t - (ch.contact_time or t)) / max(s.a3_capture_duration_s, 1e-9), 0.0), 1.0)
        ch.paid_length_m = s.a3_endpoint_chord_m + progress * (s.a3_paid_length_m - s.a3_endpoint_chord_m)
        if t >= ch.ready_time - 1e-12:
            ch.state = "READY_FOR_RETRACTION"
            ch.paid_length_m = s.a3_paid_length_m
            ch.output_stopped = True
            ch.qualified = True
            _event(events, "receiver_qualified_output_stopped", t, ch.side)
    if ch.state == "OUTPUT_BRAKING" and ch.brake_complete_time is not None and t >= ch.brake_complete_time - 1e-12:
        ch.state = "RECOVERY_REQUIRED"
        ch.output_stopped = True
        ch.qualified = False
        _event(events, "failed_shot_output_stopped", t, ch.side)


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    dt = s.controller_period_s if dt_s is None else dt_s
    if dt <= 0.0 or abs(s.duration_s / dt - round(s.duration_s / dt)) > 1e-9:
        raise AnchorA4Error("time step must divide duration")
    output_stride = round(s.output_interval_s / dt)
    if output_stride < 1 or abs(output_stride * dt - s.output_interval_s) > 1e-9:
        raise AnchorA4Error("time step must divide output interval")
    left, right = _Channel("left", case.left_outcome), _Channel("right", case.right_outcome)
    channels = (left, right)
    events: list[dict[str, float | str]] = [{"event": "master_arm_requested", "time_s": 0.0, "side": "system"}]
    samples: list[Sample] = []
    system_fault = "NONE"
    armed = False
    reset_request_processed = reset_completed = False
    rewind_requests_processed: set[int] = set()
    rewind_pending: float | None = None
    rewind_denied = 0
    retraction_start: float | None = None
    i1_event_index = 0
    i1_events = list(s.i1_result.events)
    trigger_block_reported = False

    steps = round(s.duration_s / dt)
    for index in range(steps + 1):
        t = index * dt
        heartbeat_valid = case.remote_loss_s is None or t < case.remote_loss_s + s.heartbeat_timeout_s
        master_enable = not (case.reset_request_s is not None and case.reset_request_s <= t < (case.rearm_time_s if case.rearm_time_s is not None else s.duration_s + 1.0))
        left_trigger = _trigger_active(case, "left", t, s.trigger_hold_s)
        right_trigger = _trigger_active(case, "right", t, s.trigger_hold_s)
        rewind_command = any(request <= t < request + s.rewind_hold_s + 0.100 for request in case.rewind_request_times_s)

        if case.trigger_held_at_arm and not trigger_block_reported:
            trigger_block_reported = True
            system_fault = "TRIGGER_RELEASE_REQUIRED"
            _event(events, "arm_blocked_trigger_not_released", 0.0)
        if not heartbeat_valid and system_fault == "NONE":
            system_fault = "REMOTE_TIMEOUT"
            armed = False
            for ch in channels:
                if ch.state in {"SAFE", "ARMED", "TRIGGER_VALIDATING"}:
                    ch.state = "FAULT_LATCHED"
            _event(events, "fault_REMOTE_TIMEOUT", t)
        if system_fault == "NONE" and not armed and master_enable and t >= s.arm_hold_s - 1e-12:
            armed = True
            for ch in channels:
                if ch.state == "SAFE":
                    ch.state = "ARMED"
            _event(events, "system_armed", t)

        for ch, press in ((left, case.left_trigger_press_s), (right, case.right_trigger_press_s)):
            if not ch.trigger_processed and t >= press - 1e-12:
                ch.trigger_processed = True
                if armed and ch.state == "ARMED" and heartbeat_valid:
                    ch.state = "TRIGGER_VALIDATING"
                    ch.authorize_time = press + s.trigger_hold_s
                    _event(events, "trigger_requested", t, ch.side)
                elif not case.trigger_held_at_arm:
                    _event(events, "trigger_rejected_not_armed", t, ch.side)
        if case.retry_trigger_press_s is not None and not left.retry_processed and t >= case.retry_trigger_press_s - 1e-12:
            left.retry_processed = True
            if armed and left.state == "ARMED" and heartbeat_valid:
                left.state = "TRIGGER_VALIDATING"
                left.authorize_time = case.retry_trigger_press_s + s.trigger_hold_s
                _event(events, "retry_trigger_requested", t, "left")
            else:
                _event(events, "retry_trigger_rejected", t, "left")

        for ch in channels:
            _advance_channel(s, ch, t, events)

        if case.reset_request_s is not None and not reset_request_processed and t >= case.reset_request_s - 1e-12:
            reset_request_processed = True
            _event(events, "reset_requested", t)
            if case.physical_reset_confirm_s is None:
                _event(events, "reset_denied_physical_recovery_missing", t)
        if (case.physical_reset_confirm_s is not None and not reset_completed and
                t >= case.physical_reset_confirm_s - 1e-12):
            if not master_enable and left.state == "MISFIRE_LATCHED" and left.output_stopped:
                left.state = "SAFE"
                left.attempt += 1
                left.authorize_time = left.force_time = left.contact_time = left.ready_time = None
                left.paid_length_m = 0.45693456
                left.qualified = False
                reset_completed = True
                _event(events, "physical_reset_confirmed", t, "left")
            else:
                _event(events, "reset_denied_interlock", t, "left")
                reset_completed = True
        if case.rearm_time_s is not None and reset_completed and t >= case.rearm_time_s - 1e-12 and left.state == "SAFE" and heartbeat_valid:
            armed = True
            left.state = "ARMED"
            _event(events, "left_channel_rearmed", t, "left")

        for request_index, request_time in enumerate(case.rewind_request_times_s):
            if request_index not in rewind_requests_processed and t >= request_time - 1e-12:
                rewind_requests_processed.add(request_index)
                ready = all(ch.state == "READY_FOR_RETRACTION" and ch.qualified and ch.output_stopped for ch in channels)
                lengths_close = all(abs(ch.paid_length_m - s.a3_paid_length_m) <= 1e-6 for ch in channels)
                if ready and lengths_close and heartbeat_valid and master_enable and system_fault == "NONE":
                    rewind_pending = request_time
                    _event(events, "rewind_command_validating", t)
                else:
                    rewind_denied += 1
                    _event(events, "rewind_denied_interlocks_not_satisfied", t)
        if rewind_pending is not None and retraction_start is None and t >= rewind_pending + s.rewind_hold_s - 1e-12:
            ready = all(ch.state == "READY_FOR_RETRACTION" and ch.qualified and ch.output_stopped for ch in channels)
            if ready and heartbeat_valid and master_enable:
                retraction_start = t
                for ch in channels:
                    ch.state = "RETRACTING"
                _event(events, "rewind_authorized_i1_started", t)
            else:
                rewind_denied += 1
                _event(events, "rewind_validation_aborted", t)
            rewind_pending = None

        i1_sample = s.i1_result.samples[0]
        i1_elapsed = -1.0
        if retraction_start is not None:
            i1_elapsed = max(0.0, min(t - retraction_start, s.i1_result.samples[-1].time_s))
            i1_sample = _i1_at(s.i1_result, i1_elapsed)
            while i1_event_index < len(i1_events) and float(i1_events[i1_event_index]["time_s"]) <= i1_elapsed + 1e-12:
                _event(events, "i1_" + str(i1_events[i1_event_index]["event"]), retraction_start + float(i1_events[i1_event_index]["time_s"]))
                i1_event_index += 1
            for ch in channels:
                ch.paid_length_m = i1_sample.paid_out_length_m
                if i1_sample.supervisor_state == "HOLD":
                    ch.state = "HOLD"

        recovery = any(ch.state in {"MISFIRE_LATCHED", "RECOVERY_REQUIRED"} for ch in channels)
        if system_fault != "NONE":
            global_state = "ARM_BLOCKED" if system_fault == "TRIGGER_RELEASE_REQUIRED" else "FAULT_LATCHED"
        elif retraction_start is not None:
            global_state = "I1_" + i1_sample.supervisor_state
        elif recovery:
            global_state = "RECOVERY_REQUIRED"
        elif all(ch.state == "READY_FOR_RETRACTION" for ch in channels):
            global_state = "REWIND_VALIDATING" if rewind_pending is not None else "READY_FOR_RETRACTION"
        elif any(ch.state == "READY_FOR_RETRACTION" for ch in channels):
            global_state = "WAITING_FOR_BOTH"
        elif any(ch.state not in {"SAFE", "ARMED"} for ch in channels):
            global_state = "DEPLOYING"
        elif armed:
            global_state = "ARMED"
        else:
            global_state = "ARMING" if master_enable else "DISARMED"

        if index % output_stride == 0 or index == steps:
            samples.append(Sample(
                time_s=t, global_state=global_state, system_fault=system_fault,
                heartbeat_valid=heartbeat_valid, master_enable=master_enable,
                left_trigger_command=left_trigger, right_trigger_command=right_trigger,
                rewind_command=rewind_command, left_state=left.state, right_state=right.state,
                left_attempt=left.attempt, right_attempt=right.attempt,
                left_paid_length_m=left.paid_length_m, right_paid_length_m=right.paid_length_m,
                left_output_stopped=left.output_stopped, right_output_stopped=right.output_stopped,
                left_receiver_qualified=left.qualified, right_receiver_qualified=right.qualified,
                rewind_denied_count=rewind_denied, retraction_started=retraction_start is not None,
                i1_elapsed_s=i1_elapsed, payload_height_m=i1_sample.payload_position_m if retraction_start is not None else 0.0,
                line_tension_each_n=i1_sample.line_tension_n if retraction_start is not None else 0.0,
                phase_current_each_a=i1_sample.phase_current_a if retraction_start is not None else 0.0,
                battery_current_a=i1_sample.battery_current_a if retraction_start is not None else 0.0,
                bus_voltage_v=i1_sample.bus_voltage_v if retraction_start is not None else 0.0,
            ))

    final = samples[-1]
    summary: dict[str, float | bool | str] = {
        "case": case.name, "final_global_state": final.global_state,
        "system_fault": final.system_fault, "final_left_state": final.left_state,
        "final_right_state": final.right_state, "left_attempts": final.left_attempt + 1,
        "right_attempts": final.right_attempt + 1, "rewind_denied_count": final.rewind_denied_count,
        "retraction_started": final.retraction_started,
        "retraction_start_time_s": -1.0 if retraction_start is None else retraction_start,
        "both_receivers_qualified": final.left_receiver_qualified and final.right_receiver_qualified,
        "final_payload_height_m": final.payload_height_m,
        "peak_line_tension_each_n": max(row.line_tension_each_n for row in samples),
        "peak_phase_current_each_a": max(abs(row.phase_current_each_a) for row in samples),
        "peak_battery_current_a": max(row.battery_current_a for row in samples),
        "drive_current_before_rewind_a": max(abs(row.phase_current_each_a) for row in samples if not row.retraction_started),
        "final_left_paid_length_m": final.left_paid_length_m,
        "final_right_paid_length_m": final.right_paid_length_m,
        "reset_completed": any(row["event"] == "physical_reset_confirmed" for row in events),
        "recovery_required": any(row.global_state == "RECOVERY_REQUIRED" for row in samples),
    }
    return Result(case, tuple(samples), tuple(events), summary)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def convergence_check(s: Scenario) -> dict[str, float]:
    case = next(row for row in s.cases if row.name == "nominal_sequential_dual_capture")
    base = simulate_case(s, case)
    fine = simulate_case(s, case, dt_s=s.controller_period_s / 2.0)
    return {
        "retraction_start_difference_s": abs(float(base.summary["retraction_start_time_s"]) - float(fine.summary["retraction_start_time_s"])),
        "final_height_difference_m": abs(float(base.summary["final_payload_height_m"]) - float(fine.summary["final_payload_height_m"])),
        "peak_tension_difference_n": abs(float(base.summary["peak_line_tension_each_n"]) - float(fine.summary["peak_line_tension_each_n"])),
    }


def evaluate_acceptance(s: Scenario, results: dict[str, Result]) -> dict[str, bool]:
    nominal = results["nominal_sequential_dual_capture"].summary
    held = results["trigger_held_during_arm"].summary
    retry = results["misfire_reset_retry_success"].summary
    partial = results["partial_launch_recovery_required"].summary
    snag = results["tether_snag_during_left_flight"].summary
    premature = results["premature_contact_left"].summary
    no_capture = results["left_contacts_but_does_not_capture"].summary
    accidental = results["accidental_rewind_during_flight"].summary
    sensor = results["capture_switch_stuck_true"].summary
    remote = results["remote_loss_while_arming"].summary
    conv = convergence_check(s)
    return {
        "nominal_two_channels_reach_i1_hold": bool(nominal["both_receivers_qualified"]) and bool(nominal["retraction_started"]) and str(nominal["final_global_state"]) == "I1_HOLD",
        "launch_command_never_energizes_rewind_drive": all(float(row.summary["drive_current_before_rewind_a"]) == 0.0 for row in results.values()),
        "held_trigger_blocks_arming_and_launch": str(held["system_fault"]) == "TRIGGER_RELEASE_REQUIRED" and not bool(held["retraction_started"]),
        "misfire_requires_reset_then_retry": bool(retry["reset_completed"]) and int(retry["left_attempts"]) == 2 and bool(retry["retraction_started"]),
        "partial_launch_cannot_auto_reset_or_rewind": bool(partial["recovery_required"]) and not bool(partial["reset_completed"]) and not bool(partial["retraction_started"]),
        "snag_and_premature_contact_block_rewind": not bool(snag["retraction_started"]) and not bool(premature["retraction_started"]),
        "contact_without_capture_blocks_rewind": not bool(no_capture["both_receivers_qualified"]) and not bool(no_capture["retraction_started"]),
        "accidental_early_rewind_is_denied_but_later_valid_request_works": int(accidental["rewind_denied_count"]) >= 1 and bool(accidental["retraction_started"]),
        "stuck_capture_switch_is_not_accepted_as_qualification": not bool(sensor["both_receivers_qualified"]) and not bool(sensor["retraction_started"]),
        "remote_timeout_while_arming_prevents_launch": str(remote["system_fault"]) == "REMOTE_TIMEOUT" and not bool(remote["retraction_started"]),
        "inherited_i1_limits_remain_respected": float(nominal["peak_line_tension_each_n"]) <= 2800.0 and float(nominal["peak_phase_current_each_a"]) <= 100.0 and float(nominal["peak_battery_current_a"]) <= 90.0,
        "controller_step_refinement_is_stable": conv["retraction_start_difference_s"] <= s.controller_period_s and conv["final_height_difference_m"] < 1e-9 and conv["peak_tension_difference_n"] < 1e-6,
    }
