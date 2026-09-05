from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import importlib.util
import json
import math
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

from simulation.src.odm_sim import stage12a_shared_timeline as m

ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios/stage_12a1_shared_timeline.json"


class TimelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = m.load_inputs(SCENARIO)
        cls.dynamic, cls.initial, cls.eyes, _ = m.prepare_reference(cls.inputs)
        cls.case = next(c for c in cls.dynamic.cases if c.name == "nominal_short_supported_ascent")
        w = cls.world()
        cls.initial_doc = w.snapshot()
        w.advance(101)
        cls.doc = w.snapshot()
        cls.result = w.run()
        cls.terminal_doc = w.snapshot()

    @classmethod
    def world(cls, **kwargs): return m.WorldStepper(cls.dynamic, cls.case, cls.initial, cls.eyes, **kwargs)

    def restore(self, doc=None, **kwargs):
        return m.WorldStepper.restore(self.dynamic, self.case, self.eyes, deepcopy(self.doc if doc is None else doc), **kwargs)

    def mutated(self, change):
        doc = deepcopy(self.doc)
        memory = m.decode_graph(doc["memory"])
        change(memory)
        doc["memory"] = m.encode_graph(memory)
        doc["integrity_sha256"] = m.integrity(doc)
        return doc

    def test_generated_kernel_matches_extraction_exactly(self):
        spec = importlib.util.spec_from_file_location("extract", ROOT / "scripts/extract_stage12a_supported_kernel.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(mod.generate(), (ROOT / "src/odm_sim/stage12a_supported_kernel.py").read_text())

    def test_all_21040_saved_trace_numbers_match(self):
        saved = json.loads(self.inputs.stage11b_scenario.dependency_paths["stage10b_motion_history"].read_text())
        comparison = m.compare(saved, self.result.samples)
        self.assertTrue(comparison["exact"], comparison)
        self.assertEqual(comparison["numeric_values_compared"], 21040)

    def test_reference_has_full_ascent_and_explicit_overshoot(self):
        r = self.result.summary
        self.assertTrue(r["completed"])
        self.assertAlmostEqual(r["achieved_rise_m"], .49698638272164763)
        self.assertGreater(r["maximum_height_overshoot_m"], .060)
        self.assertLess(r["maximum_height_overshoot_m"], .061)

    def test_existing_momentum_and_energy_bounds_preserved(self):
        for key, bound in (("maximum_linear_momentum_residual_n_s", 1e-8), ("maximum_angular_momentum_residual_n_m_s", 1e-6), ("maximum_mechanical_energy_residual_j", 1.0), ("maximum_thermal_energy_residual_j", 1e-6)):
            with self.subTest(key=key): self.assertLess(self.result.summary[key], bound)

    def test_no_support_release_or_new_physics(self):
        self.assertFalse(self.result.summary["support_release_occurred"])
        self.assertEqual(self.result.summary["maximum_ground_normal_n"], 0)
        self.assertEqual(self.doc["features"], dict.fromkeys(m.FEATURES, False))
        for k in ("hardware_predictive", "motion_authorized", "support_release_authorized"): self.assertIs(self.doc[k], False)

    def test_initial_json_roundtrip_preserves_infinity_sentinels(self):
        doc = json.loads(json.dumps(self.initial_doc, allow_nan=False))
        self.assertEqual(self.restore(doc).snapshot(), doc)

    def test_json_roundtrip_preserves_every_state_field(self):
        doc = json.loads(json.dumps(self.doc, allow_nan=False))
        self.assertEqual(self.restore(doc).snapshot(), doc)

    def test_continuation_equals_uninterrupted_full_trace(self):
        result = self.restore().run()
        self.assertEqual(result.samples, self.result.samples)
        self.assertEqual(result.events, self.result.events)
        self.assertEqual(result.summary, self.result.summary)

    def test_terminal_resume_does_not_run_extra_tick(self):
        w = self.restore(self.terminal_doc)
        self.assertTrue(w.finished)
        before = w.state.time_s
        self.assertEqual(w.run().summary, self.result.summary)
        self.assertEqual(before, w.state.time_s)
        with self.assertRaises(m.TimelineError): w.advance()

    def test_nonterminal_result_rejected(self):
        with self.assertRaises(m.TimelineError): self.restore().result()

    def test_batch_and_single_tick_identical(self):
        a, b = self.restore(), self.restore()
        a.advance(121)
        for _ in range(121): b.advance()
        self.assertEqual(a.snapshot(), b.snapshot())

    def test_random_restart_stress_64_boundaries(self):
        a, b = self.restore(), self.restore()
        rng = random.Random(12001)
        for _ in range(64):
            ticks = rng.randint(1, 17)
            a.advance(ticks)
            b.advance(ticks)
            b = self.restore(json.loads(json.dumps(b.snapshot(), allow_nan=False)))
            self.assertEqual(a.snapshot(), b.snapshot())

    def test_controller_tick_before_on_after(self):
        for tick in (19, 20, 21, 199, 200, 201, 399, 400, 401):
            with self.subTest(tick=tick):
                a, b = self.world(), self.world()
                a.advance(tick + 3)
                b.advance(tick)
                b = self.restore(b.snapshot())
                b.advance(3)
                self.assertEqual(a.snapshot(), b.snapshot())

    def test_interleaved_worlds_restore_physical_adapter(self):
        original = m.a5b._line_state
        a, b = self.restore(), self.restore()
        a.advance(5); b.advance(3); b.advance(2)
        self.assertIs(m.a5b._line_state, original)
        self.assertEqual(a.snapshot(), b.snapshot())

    def test_adapter_restored_after_exception(self):
        original = m.a5b._line_state
        w = self.restore()
        with patch.object(m.WorldStepper, "_step", side_effect=RuntimeError("test interruption")):
            with self.assertRaises(RuntimeError): w.advance()
        self.assertIs(m.a5b._line_state, original)

    def test_interrupted_partial_step_cannot_be_retried_or_saved(self):
        w = self.restore()
        def partial():
            w.state.axes["left"].motor_temperature_deg_c += 1
            raise RuntimeError("partial update")
        with patch.object(w, "_step", side_effect=partial):
            with self.assertRaises(RuntimeError): w.advance()
        with self.assertRaises(m.TimelineError): w.advance()
        with self.assertRaises(m.TimelineError): w.snapshot()
        self.assertEqual(self.restore().snapshot(), self.doc)

    def test_mutable_state_does_not_alias_input(self):
        before = deepcopy(self.initial)
        w = self.world(); w.advance(100)
        self.assertEqual(self.initial, before)

    def test_restored_objects_do_not_alias_document_or_each_other(self):
        a, b = self.restore(), self.restore()
        a.state.axes["left"].motor_temperature_deg_c += 1
        self.assertNotEqual(a.state.axes["left"].motor_temperature_deg_c, b.state.axes["left"].motor_temperature_deg_c)
        self.assertEqual(self.restore().snapshot(), self.doc)

    def test_graph_mutable_alias_identity_preserved(self):
        shared = [1, (2, 3)]
        value = {"a": shared, "b": shared}
        decoded = m.decode_graph(json.loads(json.dumps(m.encode_graph(value))))
        self.assertIs(decoded["a"], decoded["b"])
        self.assertIsInstance(decoded["a"][1], tuple)

    def test_immutable_tuple_identity_does_not_affect_snapshot(self):
        same = (0.0, 0.0, 0.0)
        self.assertEqual(m.encode_graph({"a": same, "b": same}), m.encode_graph({"a": tuple([0.0]*3), "b": tuple([0.0]*3)}))

    def test_graph_dataclass_type_and_runtime_axis_alias_preserved(self):
        w = self.restore()
        self.assertIsInstance(w.state, m.a5b.I2RuntimeState)
        self.assertIsInstance(w.last_eval, m.transition.Evaluation)
        self.assertIs(w.axis, w.state.axes["right"])

    def test_graph_unknown_types_rejected(self):
        for obj in (object(), Path("x"), {1: 2}):
            with self.assertRaises(m.TimelineError): m.encode_graph(obj)

    def test_graph_cycles_rejected_on_load(self):
        value = []; value.append(value)
        with self.assertRaises(m.TimelineError): m.decode_graph(m.encode_graph(value))

    def test_graph_dangling_negative_boolean_refs_rejected(self):
        for ref in (-1, 999999, True):
            with self.assertRaises(m.TimelineError): m.decode_graph({"root": {"ref": ref}, "nodes": []})

    def test_graph_unrecognized_class_and_unreachable_nodes_rejected(self):
        graph = m.encode_graph({"value": 3})
        graph["nodes"][0]["kind"] = "Path"
        with self.assertRaises(m.TimelineError): m.decode_graph(graph)
        graph = m.encode_graph({"value": 3}); graph["nodes"].append({"kind": "list", "items": []})
        with self.assertRaises(m.TimelineError): m.decode_graph(graph)

    def test_nan_and_inf_not_accepted_as_physics(self):
        for x in (math.nan, math.inf, -math.inf):
            with self.assertRaises(m.TimelineError): m.encode_graph({"temperature": x})
        w = self.restore(); w.state.axes["left"].motor_temperature_deg_c = math.nan
        with self.assertRaises(m.TimelineError): w.snapshot()

    def test_time_step_invalid_values_rejected(self):
        for dt in (0, -1, math.nan, math.inf, True, "0.001"):
            with self.subTest(dt=dt), self.assertRaises(m.TimelineError): self.world(dt_s=dt)

    def test_noncommensurate_time_step_rejected(self):
        with self.assertRaises(m.ascent.IntegrationI22CError): self.world(dt_s=.003)

    def test_invalid_tick_requests_rejected(self):
        w = self.restore()
        for ticks in (0, -1, 1.5, True):
            with self.assertRaises(m.TimelineError): w.advance(ticks)

    def test_accumulated_clock_agrees_with_integer_tick(self):
        w = self.restore()
        w.advance(777)
        self.assertAlmostEqual(w.state.time_s - w.initial_time, w.index*w.dt, places=9)

    def test_tampered_bytes_rejected(self):
        doc = deepcopy(self.doc); doc["clock"]["absolute_s"] += .001
        with self.assertRaises(m.TimelineError): self.restore(doc)

    def test_rehashed_header_clock_mismatch_rejected(self):
        doc = deepcopy(self.doc); doc["clock"]["absolute_s"] += .001; doc["integrity_sha256"] = m.integrity(doc)
        with self.assertRaises(m.TimelineError): self.restore(doc)

    def test_source_change_rejected(self):
        with patch.object(m, "source_manifest", return_value={}):
            with self.assertRaises(m.TimelineError): self.restore()

    def test_silent_geometry_change_rejected_at_resume(self):
        eyes = (tuple(x+.01 for x in self.eyes[0]), self.eyes[1])
        with self.assertRaises(m.TimelineError): m.WorldStepper.restore(self.dynamic, self.case, eyes, self.doc)

    def test_silent_command_change_rejected_at_resume(self):
        dynamic = replace(self.dynamic, commanded_rise_m=.6)
        with self.assertRaises(m.TimelineError): m.WorldStepper.restore(dynamic, self.case, self.eyes, self.doc)

    def test_silent_case_or_step_change_rejected(self):
        with self.assertRaises(m.TimelineError): m.WorldStepper.restore(self.dynamic, replace(self.case, fault="dual_drive_power_loss"), self.eyes, self.doc)
        with self.assertRaises(m.TimelineError): self.restore(dt_s=.0005)

    def test_missing_controller_timer_rejected(self):
        with self.assertRaises(m.TimelineError): self.restore(self.mutated(lambda mem: mem.pop("encoder_timer")))

    def test_missing_energy_ledger_rejected(self):
        with self.assertRaises(m.TimelineError): self.restore(self.mutated(lambda mem: mem.pop("battery_chemical_energy")))

    def test_scheduler_stride_change_rejected(self):
        with self.assertRaises(m.TimelineError): self.restore(self.mutated(lambda mem: mem.update(controller_stride=999)))

    def test_arbitrary_runtime_attribute_rejected(self):
        with self.assertRaises(m.TimelineError): self.restore(self.mutated(lambda mem: mem.update(unrecognized=True)))

    def test_wrong_body_shape_or_quaternion_rejected(self):
        for value in ((0.0,)*25, (0.0,)*26):
            with self.assertRaises(m.TimelineError): self.restore(self.mutated(lambda mem: setattr(mem["state"], "body_state_26", value)))

    def test_cable_length_reset_rejected(self):
        def change(mem): mem["state"].projectiles["left"].paid_length_m += .01
        with self.assertRaises(m.TimelineError): self.restore(self.mutated(change))

    def test_capstan_angle_reset_rejected(self):
        def change(mem): mem["state"].projectiles["right"].output_angle_rad += .1
        with self.assertRaises(m.TimelineError): self.restore(self.mutated(change))

    def test_velocity_sign_error_rejected(self):
        def change(mem): mem["state"].projectiles["left"].output_omega_rad_per_s += .1
        with self.assertRaises(m.TimelineError): self.restore(self.mutated(change))

    def test_soc_out_of_bounds_rejected(self):
        for value in (-.1, 1.1):
            with self.assertRaises(m.TimelineError): self.restore(self.mutated(lambda mem: setattr(mem["state"], "battery_soc", value)))

    def test_snapshot_schema_and_authority_rejected(self):
        for key, val in (("schema_version", 2), ("motion_authorized", True), ("hardware_predictive", True), ("support_release_authorized", True)):
            doc = deepcopy(self.doc); doc[key] = val; doc["integrity_sha256"] = m.integrity(doc)
            with self.assertRaises(m.TimelineError): self.restore(doc)

    def test_new_features_cannot_sneak_into_restart(self):
        for feature in m.FEATURES:
            doc = deepcopy(self.doc); doc["features"][feature] = True; doc["integrity_sha256"] = m.integrity(doc)
            with self.assertRaises(m.TimelineError): self.restore(doc)

    def test_scenario_cannot_enable_unimplemented_features(self):
        raw = deepcopy(self.inputs.raw)
        raw["features"]["a6_contact"] = True
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"scenario.json"; path.write_text(json.dumps(raw))
            with self.assertRaises(m.TimelineError): m.load_inputs(path)

    def test_comparison_rejects_truncated_or_structurally_changed_trace(self):
        for a, b in (([1, 2], [1]), ({"a": 1}, {"b": 1}), ({"a": True}, {"a": 1}), ([math.nan], [math.nan])):
            self.assertFalse(m.compare(a, b)["exact"])

    def test_comparison_reports_independent_numeric_error(self):
        result = m.compare({"position": [1, 3]}, {"position": [1, 3.25]})
        self.assertEqual(result["maximum_absolute_error"], .25)
        self.assertEqual(result["worst_path"], "root.position[1]")

    def test_transport_electrical_thermal_values_unchanged_at_handoff(self):
        a = self.restore(); before = m.progress_row(a)
        b = self.restore(a.snapshot())
        self.assertEqual(before, m.progress_row(b))


if __name__ == "__main__": unittest.main()
