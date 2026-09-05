"""Stage 12A-1: explicit, restartable supported-motion reference.

No distributed cable, A6 contact, Stage 11 environment, or new supervisor
feedback is enabled here. This is the equivalence gate before that coupling.
Snapshots are validated JSON data, not pickle or executable code.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass, fields, is_dataclass, replace
import hashlib
import json
import math
from pathlib import Path
import threading
from typing import Any

from . import anchor_a5b_continuous_capture_3d as a5b
from . import integration_i2_supported_ascent_3d as ascent
from . import integration_i2_supported_transition_3d as transition
from . import stage08a_multibody_3d as body
from . import stage09b3_changed_geometry_motion_3d as yoke
from . import stage10b_guides_terminations_capstan_storage as cable
from . import stage11b_sensing_fault_supervision as sensing
from .stage12a_supported_kernel import SupportedKernel, EXTRACTED_SOURCE_SHA256, KERNEL_FIELDS, INITIAL_FIELDS

ROOT = Path(__file__).resolve().parents[2]
SIDES = ("left", "right")
FEATURES = ("distributed_cable", "a6_contact", "environment_structure", "stage11b_feedback")
_BOUNDARY_LOCK = threading.Lock()


class TimelineError(ValueError):
    pass


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def integrity(value: dict) -> str:
    return digest({k: v for k, v in value.items() if k != "integrity_sha256"})


def source_manifest() -> dict[str, str]:
    paths = [*ROOT.joinpath("src/odm_sim").glob("*.py"), *ROOT.joinpath("scenarios").glob("*.json"), ROOT / "scripts/extract_stage12a_supported_kernel.py"]
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}


def plain(value: Any) -> Any:
    if is_dataclass(value): return {f.name: plain(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, Path): return str(value)
    if isinstance(value, dict): return {k: plain(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)): return [plain(v) for v in value]
    return value


@dataclass(frozen=True)
class Inputs:
    source_path: Path
    raw: dict
    cable_scenario: cable.Scenario
    stage11b_scenario: sensing.Scenario
    dependency_hashes: dict[str, str]


def load_inputs(path: str | Path) -> Inputs:
    source = Path(path).resolve()
    raw = json.loads(source.read_text(encoding="utf-8"))
    if raw.get("schema_version") != 1 or raw.get("checkpoint") != "12A-1":
        raise TimelineError("requires Stage 12A-1 schema 1")
    if any(raw.get(k) is not False for k in ("hardware_predictive", "motion_authorized", "support_release_authorized")):
        raise TimelineError("simulation-only, non-authorizing boundary required")
    if raw.get("features") != dict.fromkeys(FEATURES, False):
        raise TimelineError("all additional coupling features must be explicitly disabled in 12A-1")
    if raw.get("maximum_person_mass_kg") != 120 or raw.get("carried_system_mass_kg") != 40:
        raise TimelineError("this reference gate covers the declared 160 kg boundary")
    for value in raw.get("restart_times_s", []):
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0: raise TimelineError("invalid restart time")
    if len(raw.get("restart_times_s", [])) < 10 or raw["restart_times_s"] != sorted(set(raw["restart_times_s"])): raise TimelineError("at least ten distinct ordered restart boundaries required")
    for key, value in raw["acceptance_gates"].items():
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0: raise TimelineError(f"invalid gate {key}")
    if raw["acceptance_gates"]["reference_maximum_absolute_error"] != 0 or raw["acceptance_gates"]["restart_maximum_absolute_error"] != 0: raise TimelineError("equivalence gates must require exact equality")
    deps = {k: (ROOT / v).resolve() for k, v in raw["dependencies"].items()}
    prior = sensing.load_scenario(deps["stage11b_scenario"])
    cp = json.loads(deps["stage11b_checkpoint"].read_text(encoding="utf-8"))
    if cp.get("integrity_sha256") != integrity(cp) or cp.get("status") != "STAGE_11B_SENSING_FAULT_SUPERVISION_PASSED" or not cp.get("acceptance") or not all(v is True for v in cp["acceptance"].values()):
        raise TimelineError("Stage 11B checkpoint failed or changed")
    expected = {"scenario": deps["stage11b_scenario"], "model": Path(sensing.__file__), **prior.dependency_paths}
    if any(cp["provenance"].get(k + "_sha256") != sha(p) for k, p in expected.items()):
        raise TimelineError("Stage 11B lineage changed")
    ten = cable.load_scenario(deps["stage10b_scenario"])
    if prior.stage10b_checkpoint["provenance"]["scenario_sha256"] != sha(ten.source_path) or prior.stage10b_checkpoint["provenance"]["model_sha256"] != sha(Path(cable.__file__)):
        raise TimelineError("Stage 10B reference differs from sealed source")
    if sha(Path(ascent.__file__)) != EXTRACTED_SOURCE_SHA256:
        raise TimelineError("extracted loop no longer matches source")
    return Inputs(source, raw, ten, prior, {k: sha(v) for k, v in deps.items()})


def prepare_reference(inputs: Inputs):
    """Exactly reproduce Stage 10B's explicitly pre-timeline reconstruction.

    No reconstruction or equilibrium adjustment occurs during resume.
    This supported initial state is NOT continuous from the earlier launch.
    """
    s = inputs.cable_scenario
    cfg = s.raw["termination"]
    bundle = yoke.build_dynamic_bundle(s.stage09b3_scenario)
    base = bundle.dynamic
    changed_a5b = replace(base.i22b.i21.a5b, cable=cable.SeriesTerminationCable(
        base.i22b.i21.a5b.cable, float(cfg["axial_stiffness_n_per_m"]),
        float(cfg["axial_damping_n_s_per_m"]), float(cfg["reference_paid_length_m"])))
    dynamic = replace(base, i22b=replace(base.i22b, i21=replace(base.i22b.i21, a5b=changed_a5b)))
    state = deepcopy(bundle.reconstructed_state)
    yoke._retension(dynamic, state, bundle.cable_eyes_lower_local_m)
    state, settling = yoke._settle(dynamic, state, s.stage09b3_scenario.settle_duration_s, s.stage09b3_scenario.settle_dt_s, bundle.cable_eyes_lower_local_m)
    cp = deepcopy(dynamic.checkpoint)
    cp["absolute_time_s"], cp["runtime"] = state.time_s, yoke._serialize_runtime(state)
    return replace(dynamic, checkpoint=cp), state, bundle.cable_eyes_lower_local_m, settling


_TYPES = {cls.__name__: cls for cls in (a5b.I2RuntimeState, a5b.ProjectileRuntime, a5b.AxisState, transition.ControlContext, transition.ContactWrench, transition.Evaluation, body.BodyKernelResult)}
_SENTINELS = {"min_motion_tension", "min_wall_force_during_motion", "min_receiver_margin"}


def encode_graph(value: Any) -> dict:
    """Preserve mutable aliasing, tuple types and all retained loop memory."""
    nodes, seen = [], {}
    def visit(v, path):
        if v is None or type(v) in (bool, int, str): return v
        if type(v) is float:
            if math.isfinite(v): return v
            if v == math.inf and path in _SENTINELS: return {"positive_infinity_sentinel": path}
            raise TimelineError(f"nonfinite state at {path}")
        # Tuple identity has no state meaning. Python may intern constant
        # tuples, but JSON reconstruction must not depend on that accident.
        # Contained mutable objects still use graph references.
        if type(v) is tuple: return {"tuple": [visit(item, f"{path}[{i}]") for i, item in enumerate(v)]}
        if id(v) in seen: return {"ref": seen[id(v)]}
        index = len(nodes)
        seen[id(v)] = index
        nodes.append(None)
        if is_dataclass(v) and type(v).__name__ in _TYPES and _TYPES[type(v).__name__] is type(v):
            node = {"kind": type(v).__name__, "fields": {f.name: visit(getattr(v, f.name), path + "." + f.name) for f in fields(v)}}
        elif type(v) is dict:
            if any(type(k) is not str for k in v): raise TimelineError("state keys must be strings")
            node = {"kind": "dict", "fields": {k: visit(item, k if path == "" else path + "." + k) for k, item in v.items()}}
        elif type(v) is list:
            node = {"kind": type(v).__name__, "items": [visit(item, f"{path}[{i}]") for i, item in enumerate(v)]}
        else: raise TimelineError(f"unsupported state type {type(v).__name__} at {path}")
        nodes[index] = node
        return {"ref": index}
    return {"root": visit(value, ""), "nodes": nodes}


def decode_graph(graph: dict) -> Any:
    built, active = {}, set()
    def visit(v, path=""):
        if v is None or type(v) in (bool, int, str): return v
        if type(v) is float and math.isfinite(v): return v
        if type(v) is not dict: raise TimelineError("invalid graph value")
        if set(v) == {"tuple"} and type(v["tuple"]) is list:
            return tuple(visit(item, f"{path}[{j}]") for j, item in enumerate(v["tuple"]))
        if set(v) == {"positive_infinity_sentinel"} and v["positive_infinity_sentinel"] == path and path in _SENTINELS: return math.inf
        if set(v) != {"ref"} or type(v["ref"]) is not int or not 0 <= v["ref"] < len(graph["nodes"]): raise TimelineError("invalid graph reference")
        i = v["ref"]
        if i in active: raise TimelineError("cyclic graph is not a supported runtime state")
        if i in built: return built[i]
        active.add(i)
        n = graph["nodes"][i]
        kind = n["kind"]
        if kind in ("dict", *_TYPES):
            if set(n) != {"kind", "fields"}: raise TimelineError("invalid field node")
            if kind in _TYPES and set(n["fields"]) != {f.name for f in fields(_TYPES[kind])}: raise TimelineError("dataclass schema mismatch")
            items = {k: visit(item, k if path == "" else path + "." + k) for k, item in n["fields"].items()}
            result = items if kind == "dict" else _TYPES[kind](**items)
        elif kind == "list":
            if set(n) != {"kind", "items"}: raise TimelineError("invalid sequence node")
            items = [visit(item, f"{path}[{j}]") for j, item in enumerate(n["items"])]
            result = items
        else: raise TimelineError("unrecognized state type; no dynamic imports allowed")
        built[i] = result
        active.remove(i)
        return result
    if set(graph) != {"root", "nodes"} or type(graph["nodes"]) is not list: raise TimelineError("invalid graph schema")
    result = visit(graph["root"])
    if len(built) != len(graph["nodes"]): raise TimelineError("unreachable state nodes")
    return result


class WorldStepper(SupportedKernel):
    """One clock and explicit controller/ledger state at tick boundaries.

    The legacy physical-eye adapter temporarily patches module functions.
    Calls through this class are serialized and restored even on exceptions;
    concurrent direct calls into the old solver are outside this API contract.
    """
    def __init__(self, dynamic, case, initial_state, eyes, *, dt_s=None):
        dt = dynamic.physics_dt_s if dt_s is None else dt_s
        if isinstance(dt, bool) or not isinstance(dt, (float, int)) or not math.isfinite(dt) or dt <= 0:
            raise TimelineError("time step must be finite and positive")
        self.s, self.base, self.case, self.dt_s = dynamic, dynamic.i22b, case, dt_s
        self.eyes = tuple(tuple(v) for v in eyes)
        if len(self.eyes) != 2 or any(len(v) != 3 or any(not math.isfinite(x) for x in v) for v in self.eyes): raise TimelineError("two finite 3D cable eyes required")
        self.index, self.finished = 0, False
        self._result = None
        self._failed = False
        self._binding = digest({"dynamic": plain(dynamic), "case": plain(case), "eyes": self.eyes, "dt_s": dt})
        self._sources = source_manifest()
        with self._boundary(): self._initialize(initial_state)
        self.transport_reference = {side: (self.state.projectiles[side].paid_length_m + self.state.axes[side].retrieved_m, self.state.projectiles[side].paid_length_m - self.state.projectiles[side].output_angle_rad * self.base.i21.a5b.capstan_radius_m) for side in SIDES}
        self.validate()

    @contextmanager
    def _boundary(self):
        with _BOUNDARY_LOCK, yoke._physical_boundary(self.s, self.eyes): yield

    def validate(self):
        if self._failed: raise TimelineError("step interrupted: restore a previous valid snapshot")
        if type(self.index) is not int or not 0 <= self.index <= self.steps: raise TimelineError("invalid next tick")
        if self.controller_stride != round(self.s.controller_period_s/self.dt) or self.output_stride != round(self.s.output_interval_s/self.dt) or self.steps != round(self.s.duration_s/self.dt): raise TimelineError("scheduler periods disagree with input contract")
        expected = self.initial_time + self.index * self.dt
        if abs(self.state.time_s - expected) > 1e-7: raise TimelineError("absolute clock disagrees with integer tick")
        if len(self.state.body_state_26) != 26 or any(not math.isfinite(x) for x in self.state.body_state_26): raise TimelineError("invalid 26-state body")
        for offset in (3, 16):
            if abs(sum(x*x for x in self.state.body_state_26[offset:offset+4]) - 1) > 1e-6: raise TimelineError("invalid body quaternion")
        if not 0 <= self.state.battery_soc <= 1: raise TimelineError("invalid battery state of charge")
        if self.state.battery_temperature_deg_c <= -273.15 or self.state.bus_voltage_v <= 0: raise TimelineError("invalid electrical/thermal state")
        if set(self.state.axes) != set(SIDES) or set(self.state.projectiles) != set(SIDES): raise TimelineError("exactly two axes/projectiles required")
        for side in SIDES:
            p, a = self.state.projectiles[side], self.state.axes[side]
            if p.side != side or p.paid_length_m <= 0: raise TimelineError("invalid line identity or paid length")
            invariant, angle_invariant = self.transport_reference[side]
            if abs(p.paid_length_m + a.retrieved_m - invariant) > 1e-8: raise TimelineError("cable length discontinuity")
            if abs(p.paid_length_m - p.output_angle_rad*self.base.i21.a5b.capstan_radius_m - angle_invariant) > 1e-8: raise TimelineError("capstan angle/length discontinuity")
            if abs(p.output_omega_rad_per_s + a.omega_rad_per_s) > 1e-9: raise TimelineError("capstan velocity sign mismatch")
        if not 0 <= self.brake_fraction <= 1: raise TimelineError("invalid brake fraction")

    def advance(self, ticks=1):
        if type(ticks) is not int or ticks <= 0: raise TimelineError("ticks must be a positive integer")
        if self.finished: raise TimelineError("cannot step beyond terminal boundary")
        self.validate()
        try:
            with self._boundary():
                for _ in range(ticks):
                    self._step()
                    if self.finished: break
            self.validate()
        except BaseException:
            self._failed = True
            raise
        return self.finished

    def run(self):
        if not self.finished: self.advance(self.steps - self.index + 1)
        return self.result()

    def result(self):
        if not self.finished: raise TimelineError("run is not terminal")
        if self._result is None:
            with self._boundary(): self._result = self._finish()
        return self._result

    def snapshot(self):
        self.validate()
        if self._sources != source_manifest(): raise TimelineError("sources changed during this run")
        # The cached Result is presentation, not solver state. Final report
        # scratch variables may be present and are explicitly allowlisted.
        excluded = {"s", "base", "case", "_result", "_binding", "_sources", "_failed"}
        memory = {k: v for k, v in self.__dict__.items() if k not in excluded}
        doc = {"schema_version": 1, "kind": "STAGE_12A1_SUPPORTED_RUNTIME", "hardware_predictive": False, "motion_authorized": False, "support_release_authorized": False,
               "configuration_sha256": self._binding, "source_manifest": self._sources,
               "clock": {"origin_absolute_s": self.initial_time, "next_tick": self.index, "dt_s": self.dt, "absolute_s": self.state.time_s},
               "features": dict.fromkeys(FEATURES, False), "memory": encode_graph(memory)}
        doc["integrity_sha256"] = integrity(doc)
        return doc

    @classmethod
    def restore(cls, dynamic, case, eyes, document, *, dt_s=None):
        doc = deepcopy(document)
        required = {"schema_version", "kind", "hardware_predictive", "motion_authorized", "support_release_authorized", "configuration_sha256", "source_manifest", "clock", "features", "memory", "integrity_sha256"}
        if set(doc) != required or doc.get("schema_version") != 1 or doc.get("kind") != "STAGE_12A1_SUPPORTED_RUNTIME" or integrity(doc) != doc.get("integrity_sha256"): raise TimelineError("invalid snapshot schema or integrity")
        if any(doc.get(k) is not False for k in ("hardware_predictive", "motion_authorized", "support_release_authorized")) or doc["features"] != dict.fromkeys(FEATURES, False): raise TimelineError("invalid snapshot authority or feature boundary")
        dt = dynamic.physics_dt_s if dt_s is None else dt_s
        binding = digest({"dynamic": plain(dynamic), "case": plain(case), "eyes": eyes, "dt_s": dt})
        if binding != doc["configuration_sha256"] or doc["source_manifest"] != source_manifest(): raise TimelineError("snapshot belongs to different inputs or source bytes")
        memory = decode_graph(doc["memory"])
        allowed = (KERNEL_FIELDS - {"s", "base", "case"}) | {"eyes", "finished", "transport_reference"}
        required_memory = (INITIAL_FIELDS - {"base"}) | {"index", "dt_s", "transport_reference", "eyes", "finished"}
        if type(memory) is not dict or not required_memory <= memory.keys() or memory.keys() - allowed: raise TimelineError("invalid runtime memory keys")
        obj = cls.__new__(cls)
        obj.__dict__.update(memory)
        obj.s, obj.base, obj.case = dynamic, dynamic.i22b, case
        obj._binding, obj._sources, obj._result = binding, doc["source_manifest"], None
        obj._failed = False
        if obj.eyes != tuple(tuple(v) for v in eyes) or obj.dt != dt: raise TimelineError("runtime input mismatch")
        if doc["clock"] != {"origin_absolute_s": obj.initial_time, "next_tick": obj.index, "dt_s": obj.dt, "absolute_s": obj.state.time_s}: raise TimelineError("snapshot clock header mismatch")
        obj.validate()
        if encode_graph(memory) != doc["memory"]: raise TimelineError("noncanonical state graph")
        return obj


def compare(reference: Any, candidate: Any) -> dict:
    """Strict shape/type check and maximum numeric difference (no zip truncation)."""
    mismatches, numeric_count, maximum, worst = [], 0, 0.0, ""
    def walk(a, b, path):
        nonlocal numeric_count, maximum, worst
        if type(a) in (int, float) and type(b) in (int, float):
            if not math.isfinite(a) or not math.isfinite(b): mismatches.append(path + ": nonfinite"); return
            numeric_count += 1
            delta = abs(a-b)
            if delta > maximum: maximum, worst = delta, path
        elif type(a) is dict and type(b) is dict:
            if a.keys() != b.keys(): mismatches.append(path + ": keys")
            for k in a.keys() & b.keys(): walk(a[k], b[k], path + "." + k)
        elif type(a) in (list, tuple) and type(b) in (list, tuple):
            if len(a) != len(b): mismatches.append(path + ": length")
            for i, (x,y) in enumerate(zip(a,b)): walk(x,y,f"{path}[{i}]")
        elif type(a) is not type(b) or a != b: mismatches.append(path + ": value/type")
    walk(reference, candidate, "root")
    return {"numeric_values_compared": numeric_count, "maximum_absolute_error": maximum, "worst_path": worst, "structural_mismatches": mismatches, "exact": not mismatches and maximum == 0}


def progress_row(w: WorldStepper) -> dict:
    k = body._kinematics(w.base.i21.a5b.body, w.state.body_state_26)
    return {"tick": w.index, "elapsed_s": w.index*w.dt, "absolute_s": w.state.time_s,
            "phase": w.phase, "fault": w.fault, "com_m": list(k["com"]), "com_velocity_m_per_s": list(k["com_v"]),
            "body_state_26": list(w.state.body_state_26),
            "paid_length_m": {s: w.state.projectiles[s].paid_length_m for s in SIDES},
            "battery_soc": w.state.battery_soc, "battery_temperature_deg_c": w.state.battery_temperature_deg_c,
            "motor_temperature_deg_c": {s: w.state.axes[s].motor_temperature_deg_c for s in SIDES},
            "esc_temperature_deg_c": {s: w.state.axes[s].esc_temperature_deg_c for s in SIDES},
            "brake_fraction": w.brake_fraction, "external_work_j": w.external_work, "actuator_work_j": w.actuator_work,
            "battery_chemical_energy_j": w.battery_chemical_energy}


def run_verification(inputs: Inputs, *, progress=None) -> dict:
    """Independent unchanged solver, sealed trace, restarts, faults, refinement."""
    def note(msg):
        if progress: progress(msg)
    note("prepare supported reference")
    dynamic, initial, eyes, _settle = prepare_reference(inputs)
    case = next(c for c in dynamic.cases if c.name == "nominal_short_supported_ascent")
    note("run unchanged solver")
    old = yoke._run_case(dynamic, case, eyes, initial)
    note("run explicit-state solver")
    w = WorldStepper(dynamic, case, initial, eyes)
    new = w.run()
    old_history = json.loads(inputs.stage11b_scenario.dependency_paths["stage10b_motion_history"].read_text(encoding="utf-8"))
    note("chain JSON restarts across controller and motion phases")
    chain = WorldStepper(dynamic, case, initial, eyes)
    rows, example = [], None
    for elapsed in inputs.raw["restart_times_s"]:
        tick = round(elapsed/chain.dt)
        if abs(tick*chain.dt - elapsed) > 1e-12: raise TimelineError("restart must be on a physics tick")
        if tick > chain.index: chain.advance(tick - chain.index)
        before = progress_row(chain)
        saved = json.loads(json.dumps(chain.snapshot(), allow_nan=False))
        chain = WorldStepper.restore(dynamic, case, eyes, saved)
        rows.append({"elapsed_s": elapsed, "phase": chain.phase, "before": before, "after": progress_row(chain), "exact": before == progress_row(chain), "snapshot_bytes": len(json.dumps(saved)), "snapshot_sha256": saved["integrity_sha256"]})
        if elapsed == 2.5: example = saved
    resumed = chain.run()
    # Terminal serialization/reload must not repeat the last controller tick.
    terminal_doc = chain.snapshot()
    terminal = WorldStepper.restore(dynamic, case, eyes, terminal_doc)
    terminal_result = terminal.result()
    note("run half-step refinement")
    fine = WorldStepper(dynamic, case, initial, eyes, dt_s=dynamic.physics_dt_s/2).run()
    refinement = {"coarse_dt_s": dynamic.physics_dt_s, "fine_dt_s": dynamic.physics_dt_s/2,
                  "final_position_difference_m": body.norm(body.sub(tuple(new.summary["final_com_m"]), tuple(fine.summary["final_com_m"]))),
                  "peak_tension_difference_n": abs(new.summary["maximum_tension_n"] - fine.summary["maximum_tension_n"]),
                  "height_event_difference_s": abs(ascent._event_time(new, "commanded_height_band_entered") - ascent._event_time(fine, "commanded_height_band_entered")),
                  "fine_summary": fine.summary}
    faults = {}
    for kind in ("remote_heartbeat_loss", "dual_drive_power_loss", "right_encoder_stuck"):
        note("fault equivalence: " + kind)
        fault_case = ascent.Case(name="stage12a1_" + kind, fault=kind, fault_time_s=2.5)
        old_fault = yoke._run_case(dynamic, fault_case, eyes, initial)
        run = WorldStepper(dynamic, fault_case, initial, eyes)
        run.advance(round(2.52/run.dt))
        run = WorldStepper.restore(dynamic, fault_case, eyes, json.loads(json.dumps(run.snapshot(), allow_nan=False)))
        new_fault = run.run()
        faults[kind] = {"summary": new_fault.summary, "summary_comparison": compare(old_fault.summary, new_fault.summary), "trace_comparison": compare(old_fault.samples, new_fault.samples), "event_comparison": compare(old_fault.events, new_fault.events)}
    result = {"boundary": {"checkpoint": "12A-1", "simulation_only": True, "supported_motion_only": True, "continuous_launch_to_stop": False, "additional_physics_enabled": dict.fromkeys(FEATURES, False), "physical_stop_proven": False},
              "reference_summary": new.summary, "reference_trace": list(new.samples), "events": list(new.events),
              "sealed_trace_comparison": compare(old_history, list(new.samples)), "legacy_trace_comparison": compare(old.samples, new.samples),
              "legacy_summary_comparison": compare(old.summary, new.summary), "legacy_event_comparison": compare(old.events, new.events),
              "restart_boundaries": rows, "restart_trace_comparison": compare(new.samples, resumed.samples), "restart_summary_comparison": compare(new.summary, resumed.summary),
              "terminal_restart_comparison": compare(resumed.summary, terminal_result.summary),
              "refinement": refinement, "legacy_fault_equivalence": faults,
              "initial_absolute_s": initial.time_s, "final_absolute_s": w.state.time_s, "total_physics_steps": w.index,
              "example_restart": example, "sources": source_manifest(), "scenario_sha256": sha(inputs.source_path), "dependency_hashes": inputs.dependency_hashes}
    result["acceptance"] = evaluate_gates(inputs, result)
    return result


def evaluate_gates(inputs: Inputs, result: dict) -> dict[str, bool]:
    g, r, f = inputs.raw["acceptance_gates"], result["reference_summary"], result["refinement"]
    exact_keys = ("sealed_trace_comparison", "legacy_trace_comparison", "legacy_summary_comparison", "legacy_event_comparison", "restart_trace_comparison", "restart_summary_comparison", "terminal_restart_comparison")
    gates = {key + "_exact": result[key]["exact"] for key in exact_keys}
    gates.update({
        "all_restart_boundaries_field_exact": len(result["restart_boundaries"]) == len(inputs.raw["restart_times_s"]) and all(row["exact"] for row in result["restart_boundaries"]),
        "absolute_clock_preserved": abs(result["final_absolute_s"] - result["initial_absolute_s"] - result["total_physics_steps"]*f["coarse_dt_s"]) < 1e-7,
        "nominal_completed_with_brakes_held": r["completed"] and r["fault_code"] == "NONE" and r["holding_brakes_applied_at_terminal"],
        "wall_retained_ground_unused_receivers_retained": r["minimum_wall_normal_during_motion_n"] > 0 and r["maximum_ground_normal_n"] == 0 and r["receiver_seated_throughout"] and not r["support_release_occurred"],
        "position_refinement": f["final_position_difference_m"] <= g["maximum_refinement_final_position_difference_m"],
        "tension_refinement": f["peak_tension_difference_n"] <= g["maximum_refinement_peak_tension_difference_n"],
        "event_refinement": f["height_event_difference_s"] <= g["maximum_refinement_height_event_difference_s"],
        "mechanical_energy_accounted": r["maximum_mechanical_energy_residual_j"] <= g["maximum_mechanical_energy_residual_j"],
        "linear_momentum_accounted": r["maximum_linear_momentum_residual_n_s"] <= g["maximum_linear_momentum_residual_n_s"],
        "angular_momentum_accounted": r["maximum_angular_momentum_residual_n_m_s"] <= g["maximum_angular_momentum_residual_n_m_s"],
        "thermal_energy_accounted": r["maximum_thermal_energy_residual_j"] <= g["maximum_thermal_energy_residual_j"],
        "legacy_fault_traces_events_summaries_exact": len(result["legacy_fault_equivalence"]) == 3 and all(row[key]["exact"] for row in result["legacy_fault_equivalence"].values() for key in ("summary_comparison", "trace_comparison", "event_comparison")),
        "no_new_physics_or_hardware_claim": not result["boundary"]["continuous_launch_to_stop"] and not any(result["boundary"]["additional_physics_enabled"].values()) and not result["boundary"]["physical_stop_proven"],
    })
    return gates
