from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
import math
from pathlib import Path
import tempfile
import unittest

from simulation.src.odm_sim import stage11b_sensing_fault_supervision as m

ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios/stage_11b_sensing_fault_supervision.json"
OUT = ROOT / "results/stage_11b/candidate_sensing_fault_supervision"


class Stage11BTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = m.load_scenario(SCENARIO)
        cls.audit, cls.gates = m.analyze(cls.s)
        cls.cp = json.loads((OUT / "stage_11b_checkpoint.json").read_text())

    def signals(self):
        return m._signals(self.s, 2.5, 0, [0.0] * 4)

    def observe(self, changes, *, duration=.2, feedback=True):
        monitor = m.Supervisor(self.s.supervision)
        for i in range(round(duration / .01) + 1):
            signals = self.signals()
            signals.update(changes)
            monitor.update(i * .01, signals, brake_feedback=feedback)
        return monitor

    def changed_scenario(self, mutate):
        raw = deepcopy(self.s.raw)
        raw["dependencies"] = {k: str(v) for k, v in self.s.dependency_paths.items()}
        mutate(raw)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scenario.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            return m.load_scenario(path)

    def test_scope_never_proves_physical_stopping(self):
        self.assertFalse(self.audit["boundary"]["physical_stop_proven"])
        self.assertFalse(self.audit["boundary"]["fault_response_fed_back_into_mechanics"])
        self.assertTrue(all(not r["physical_stop_proven"] for r in self.audit["fault_cases"].values()))

    def test_full_ascent_replayed(self):
        self.assertAlmostEqual(self.s.supervision["duration_s"], self.s.motion_history[-1]["elapsed_i2_2c_s"])
        self.assertGreater(self.s.motion_history[-1]["rise_m"], .49)
        self.assertEqual(len(self.s.motion_history), 525)

    def test_nominal_signals_consume_sealed_upstream_outputs(self):
        signals = self.signals()
        self.assertEqual(signals["capstan_traction_margin"], self.s.stage10b_checkpoint["boundary_summary"]["nominal_capstan_traction_margin"])
        self.assertEqual(signals["lateral_displacement_m"], self.s.stage11a_checkpoint["boundary_summary"]["maximum_crosswind_displacement_m"])
        self.assertEqual(signals["obstacle_clearance_m"], self.s.stage11a_checkpoint["boundary_summary"]["nominal_obstacle_clearance_m"])
        self.assertAlmostEqual(signals["attachment_quality"], self.s.stage_a6_checkpoint["boundary_summary"]["nominal_keeper_development_capacity_factor"] / 1.4)

    def test_duplicate_initial_control_boundary_is_normalized(self):
        times = [r["elapsed_i2_2c_s"] for r in self.s.motion_history]
        self.assertTrue(all(b > a for a, b in zip(times, times[1:])))

    def test_interpolation_endpoints_and_midpoint(self):
        rows = self.s.motion_history
        for row in (rows[0], rows[200], rows[-1]):
            actual = m._interpolate(rows, row["elapsed_i2_2c_s"])
            self.assertAlmostEqual(actual["left_tension_n"], row["left_tension_n"])
            self.assertTrue(actual["left_receiver_seated"])
        t = (rows[199]["elapsed_i2_2c_s"] + rows[200]["elapsed_i2_2c_s"]) / 2
        self.assertAlmostEqual(m._interpolate(rows, t)["rise_m"], (rows[199]["rise_m"] + rows[200]["rise_m"]) / 2)

    def test_noise_statistics_match_unit_normal(self):
        stats = self.audit["noise_benchmark"]
        self.assertEqual(stats["count"], 50000)
        self.assertLess(abs(stats["mean"]), .02)
        self.assertLess(abs(stats["standard_deviation"] - 1), .02)

    def test_noise_is_repeatable_and_seed_sensitive(self):
        self.assertEqual(m.gaussian_sequence(100, 42), m.gaussian_sequence(100, 42))
        self.assertNotEqual(m.gaussian_sequence(100, 42), m.gaussian_sequence(100, 43))

    def test_noise_statistics_independent_known_values(self):
        row = m.noise_statistics([-2, 0, 2])
        self.assertEqual(row["mean"], 0)
        self.assertAlmostEqual(row["standard_deviation"], math.sqrt(8 / 3))

    def test_noise_invalid_arguments_rejected(self):
        for count in (0, -1, 1.2):
            with self.subTest(count=count), self.assertRaises(m.Stage11BError):
                m.gaussian_sequence(count, 1)
        with self.assertRaises(m.Stage11BError):
            m.noise_statistics([math.nan])

    def test_low_pass_matches_one_time_constant_reference(self):
        row = m.exact_low_pass_step(initial=0, target=1, time_constant_s=.1, time_step_s=.001, steps=100)
        self.assertAlmostEqual(row["computed"], 1 - math.exp(-1), places=13)

    def test_low_pass_refinement_and_nonzero_initial(self):
        a = m.exact_low_pass_step(initial=2, target=-3, time_constant_s=.1, time_step_s=.01, steps=20)
        b = m.exact_low_pass_step(initial=2, target=-3, time_constant_s=.1, time_step_s=.005, steps=40)
        self.assertAlmostEqual(a["computed"], b["computed"], places=13)
        self.assertAlmostEqual(a["computed"], -3 + 5 * math.exp(-2), places=13)

    def test_filter_invalid_steps_and_time_constant(self):
        with self.assertRaises(m.Stage11BError):
            m.exact_low_pass_step(initial=0, target=1, time_constant_s=0, time_step_s=.01, steps=1)

    def test_sampled_delay_exact_interpolation(self):
        self.assertAlmostEqual(m.sampled_delay([0, .4, .8], [0, 4, 8], .5, .2), 3)
        self.assertAlmostEqual(m.sampled_delay([0, .4, .8], [0, 4, 8], .5, .1), 4)

    def test_sampled_delay_initial_and_final_hold(self):
        self.assertEqual(m.sampled_delay([0, .4], [2, 4], 0, .2), 2)
        self.assertEqual(m.sampled_delay([0, .4], [2, 4], 2, 0), 4)

    def test_sampled_delay_irregular_history(self):
        self.assertAlmostEqual(m.sampled_delay([0, .1, .7, 1], [0, 1, 7, 10], .9, .1), 8)

    def test_sampled_delay_rejects_invalid_history(self):
        for times, vals in (([], []), ([0, 0], [1, 2]), ([0, 1], [1]), ([0, 1], [1, math.inf])):
            with self.subTest(times=times), self.assertRaises(m.Stage11BError):
                m.sampled_delay(times, vals, 1, 0)

    def test_sensor_range_resolves_overload(self):
        self.assertGreater(self.s.supervision["tension_sensor_saturation_n"], self.s.supervision["load_limit_n"])
        self.assertEqual(self.audit["fault_cases"]["cable_snag_overload"]["detector"], "LOAD_OVERLIMIT")
        self.assertEqual(self.audit["fault_cases"]["slack_pickup_rate_spike"]["detector"], "TENSION_RATE_SPIKE")

    def test_exact_load_threshold_trips(self):
        self.assertEqual(self.observe({"left_tension_n": 2500, "right_tension_n": 2500}).primary, "LOAD_OVERLIMIT")
        self.assertEqual(self.observe({"left_tension_n": 2499, "right_tension_n": 2499}).primary, "NONE")

    def test_stale_boundary_is_strict(self):
        self.assertEqual(self.observe({"sensor_timestamp_age_s": .08}).primary, "NONE")
        self.assertEqual(self.observe({"sensor_timestamp_age_s": .08001}).primary, "SENSOR_TIMESTAMP_STALE")

    def test_watchdog_ages_grow_after_actual_failure(self):
        for name in ("remote_timeout", "controller_watchdog_freeze", "left_axis_heartbeat_loss"):
            latency = self.audit["fault_cases"][name]["detection_latency_s"]
            self.assertGreaterEqual(latency, .1 - 1e-12)
            self.assertLessEqual(latency, .12)

    def test_debounce_rejects_short_dropout(self):
        monitor = m.Supervisor(self.s.supervision)
        for i in range(10):
            sig = self.signals()
            if i in (1, 2): sig["left_encoder_m_per_s"] = None
            monitor.update(i * .01, sig)
        self.assertEqual(monitor.primary, "NONE")

    def test_debounce_detects_persistent_dropout(self):
        monitor = self.observe({"left_encoder_m_per_s": None})
        self.assertEqual(monitor.primary, "ENCODER_DROPOUT")
        self.assertAlmostEqual(monitor.detection_time, .03)

    def test_bias_requires_persistence(self):
        sig = self.signals()
        monitor = self.observe({"left_tension_n": sig["left_tension_n"] + 151})
        self.assertEqual(monitor.primary, "TENSION_REDUNDANCY_DISAGREEMENT")
        self.assertAlmostEqual(monitor.detection_time, .04)

    def test_declared_asymmetric_load_reference_avoids_false_trip(self):
        monitor = self.observe({"left_tension_n": 1000, "right_tension_n": 500, "expected_tension_difference_n": 500})
        self.assertEqual(monitor.primary, "NONE")

    def test_common_mode_slow_bias_is_explicit_blind_spot(self):
        monitor = m.Supervisor(self.s.supervision)
        for i in range(101):
            sig = self.signals()
            sig["left_tension_n"] += i * 3
            sig["right_tension_n"] += i * 3
            monitor.update(i * .01, sig)
        self.assertEqual(monitor.primary, "NONE")
        self.assertIn("independent_load_observer_validation_common_mode_sensor_bias_and_unobservable_faults", self.s.not_modeled)

    def test_latched_stop_survives_fault_disappearance(self):
        monitor = self.observe({"remote_age_s": 1}, duration=.1)
        monitor.update(.2, self.signals(), brake_feedback=True)
        self.assertEqual(monitor.primary, "REMOTE_TIMEOUT")
        self.assertTrue(monitor.brake_command)

    def test_brake_feedback_without_command_does_not_authorize_hold(self):
        monitor = self.observe({}, feedback=True)
        self.assertFalse(monitor.brake_feedback)
        self.assertEqual(monitor.terminal, "RUN_COMPLETE_NO_FAULT")

    def test_missing_brake_feedback_is_hazardous(self):
        monitor = self.observe({"remote_age_s": 1}, feedback=False)
        self.assertIn("BRAKE_FEEDBACK_MISMATCH", monitor.secondary)
        self.assertEqual(monitor.terminal, "EXTERNAL_SUPPORT_REQUIRED_BRAKE_UNCONFIRMED")

    def test_late_brake_feedback_does_not_clear_failed_confirmation(self):
        monitor = self.observe({"remote_age_s": 1}, feedback=False)
        monitor.update(.3, self.signals(), brake_feedback=True)
        self.assertEqual(monitor.terminal, "EXTERNAL_SUPPORT_REQUIRED_BRAKE_UNCONFIRMED")

    def test_common_power_loss_removes_feedback(self):
        monitor = self.observe({"bus_voltage_v": 0, "brake_feedback_available": False})
        self.assertEqual(monitor.primary, "COMMON_POWER_LOSS")
        self.assertFalse(monitor.brake_feedback)

    def test_secondary_keeper_loss_overrides_earlier_stop_classification(self):
        monitor = self.observe({"remote_age_s": 1})
        sig = self.signals()
        sig["left_receiver_seated"] = False
        monitor.update(.3, sig, brake_feedback=True)
        self.assertEqual(monitor.primary, "REMOTE_TIMEOUT")
        self.assertIn("RECEIVER_RETENTION_LOSS", monitor.secondary)
        self.assertEqual(monitor.terminal, "EXTERNAL_SUPPORT_REQUIRED_PHYSICAL_HAZARD")

    def test_hazard_is_visible_when_another_detector_has_priority(self):
        monitor = self.observe({"bus_voltage_v": 0, "left_receiver_seated": False})
        self.assertEqual(monitor.primary, "COMMON_POWER_LOSS")
        self.assertTrue(monitor.hazard_latched)

    def test_hazard_latches_after_transient_collision(self):
        monitor = self.observe({"obstacle_clearance_m": -.1})
        monitor.update(.3, self.signals(), brake_feedback=True)
        self.assertTrue(monitor.hazard_latched)

    def test_signal_nonfinite_and_future_time_rejected(self):
        for change in ({"left_tension_n": math.nan}, {"bus_voltage_v": math.inf}, {"sensor_timestamp_age_s": -.1}):
            with self.subTest(change=change): self.assertEqual(self.observe(change).primary, "SIGNAL_INVALID")

    def test_time_cannot_reverse_or_duplicate(self):
        monitor = self.observe({})
        for time_s in (.2, .1, -1, math.nan):
            with self.subTest(time=time_s), self.assertRaises(m.Stage11BError):
                monitor.update(time_s, self.signals())

    def test_hazard_outcome_ignores_case_oracle(self):
        case = deepcopy(self.s.cases["keeper_retention_loss"])
        case.update(expected_hazardous=False, expected_terminal="RUN_COMPLETE_NO_FAULT")
        row = m.simulate_case(self.s, "arbitrary_name", case)
        self.assertTrue(row["hazardous_outcome"])
        self.assertFalse(row["campaign_pass"])

    def test_every_named_case_has_event_response_and_terminal(self):
        for name, row in self.audit["fault_cases"].items():
            with self.subTest(case=name):
                self.assertTrue(row["campaign_pass"])
                self.assertEqual(row["events"][-1]["terminal"], row["terminal"])
                if row["injection"] != "none":
                    self.assertIsNotNone(row["detection_time_s"])
                    self.assertTrue(row["left_brake_command"] and row["right_brake_command"])
                    self.assertFalse(row["left_motor_enable"] or row["right_motor_enable"])

    def test_nominal_noise_seeds_have_no_false_trip(self):
        rows = self.audit["nominal_noise_seeds"]
        self.assertEqual(len(rows), 128)
        self.assertTrue(all(r["detector"] == "NONE" for r in rows))

    def test_nominal_run_has_no_fault_and_no_brake_command(self):
        row = self.audit["fault_cases"]["nominal_sensor_noise"]
        self.assertEqual(row["terminal"], "RUN_COMPLETE_NO_FAULT")
        self.assertFalse(row["left_brake_command"])

    def test_all_fault_latencies_are_bounded(self):
        for row in self.audit["fault_cases"].values():
            if row["detection_latency_s"] is not None:
                self.assertGreaterEqual(row["detection_latency_s"], 0)
                self.assertLessEqual(row["detection_latency_s"], .15)

    def test_half_step_keeps_fault_classifications(self):
        raw = deepcopy(self.s.raw)
        raw["supervision"]["time_step_s"] = .005
        finer = replace(self.s, raw=raw)
        for name in ("nominal_sensor_noise", "remote_timeout", "left_encoder_dropout", "slack_pickup_rate_spike", "keeper_retention_loss"):
            row = m.simulate_case(finer, name, finer.cases[name])
            self.assertEqual(row["detector"], self.audit["fault_cases"][name]["detector"])
            self.assertEqual(row["terminal"], self.audit["fault_cases"][name]["terminal"])

    def test_off_grid_trigger_detection_is_sample_bounded(self):
        raw = deepcopy(self.s.raw)
        raw["supervision"]["fault_trigger_time_s"] = 2.503
        changed = replace(self.s, raw=raw)
        row = m.simulate_case(changed, "keeper_retention_loss", changed.cases["keeper_retention_loss"])
        self.assertGreater(row["detection_latency_s"], 0)
        self.assertLess(row["detection_latency_s"], .01)

    def test_halton_reference_values_and_repeatability(self):
        self.assertEqual([m.halton(i, 2) for i in (1, 2, 3, 4)], [.5, .25, .75, .125])
        a = self.audit["detector_uncertainty_campaign"]
        raw = deepcopy(self.s.raw)
        raw["campaigns"]["halton_detector_samples"] = 20
        self.assertEqual(m.detector_uncertainty_campaign(replace(self.s, raw=raw))["rows"], a["rows"][:20])

    def test_uncertainty_runs_real_supervisor_and_exposes_no_trip_region(self):
        campaign = self.audit["detector_uncertainty_campaign"]
        self.assertEqual(campaign["sample_count"], 4096)
        self.assertEqual(sum(campaign["classification_counts"].values()), 4096)
        self.assertGreater(campaign["classification_counts"]["NONE"], 0)
        self.assertGreater(campaign["classification_counts"]["TENSION_RATE_SPIKE"], 0)
        self.assertTrue(all((row["detection_time_s"] is None) == (row["classification"] == "NONE") for row in campaign["rows"]))

    def test_latency_sweep_exercises_monitor(self):
        rows = self.audit["latency_sweep"]
        self.assertEqual([r["detector"] for r in rows[:5]], ["NONE"] * 5)
        self.assertTrue(all(r["detector"] == "SENSOR_TIMESTAMP_STALE" for r in rows[5:]))

    def test_unknown_injection_cannot_silently_pass(self):
        case = deepcopy(self.s.cases["nominal_sensor_noise"])
        case["injection"] = "typo"
        with self.assertRaises(m.Stage11BError): m.simulate_case(self.s, "typo", case)

    def test_invalid_scenario_scope_and_parameters(self):
        for key, val in (("duration_s", 20), ("time_step_s", .1), ("tension_sensor_saturation_n", 1000), ("fault_trigger_time_s", 10.47), ("noise_standard_deviation_tension_n", math.inf)):
            with self.subTest(key=key), self.assertRaises(m.Stage11BError):
                self.changed_scenario(lambda raw: raw["supervision"].update({key: val}))
        with self.assertRaises(m.Stage11BError): self.changed_scenario(lambda raw: raw.update(hardware_predictive=True))

    def test_json_only_threshold_change_takes_effect(self):
        changed = self.changed_scenario(lambda raw: raw["supervision"].update(tension_disagreement_n=300))
        monitor = m.Supervisor(changed.supervision)
        sig = self.signals(); sig["left_tension_n"] += 250
        monitor.update(0, sig); monitor.update(.1, sig)
        self.assertEqual(monitor.primary, "NONE")

    def test_history_tampering_is_rejected_by_sealed_lineage(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.json"
            history = deepcopy(self.s.motion_history); history[100]["rise_m"] += .01
            path.write_text(json.dumps(history))
            with self.assertRaises(m.Stage11BError):
                self.changed_scenario(lambda raw: raw["dependencies"].update(stage10b_motion_history=str(path)))

    def test_dependency_checkpoint_tampering_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "checkpoint.json"
            cp = deepcopy(self.s.stage11a_checkpoint); cp["status"] = "FAKE"
            path.write_text(json.dumps(cp))
            with self.assertRaises(m.Stage11BError):
                self.changed_scenario(lambda raw: raw["dependencies"].update(stage11a_checkpoint=str(path)))

    def test_all_acceptance_gates_pass(self):
        self.assertEqual(len(self.gates), 23)
        self.assertTrue(all(self.gates.values()))

    def test_every_failed_gate_prevents_sealing(self):
        for name in self.gates:
            failed = dict(self.gates); failed[name] = False
            self.assertIsNone(m.seal_checkpoint(self.s, self.audit, failed))

    def test_forged_short_acceptance_map_cannot_seal(self):
        self.assertIsNone(m.seal_checkpoint(self.s, self.audit, {"fake": True}))

    def test_checkpoint_hash_detects_tampering(self):
        self.assertEqual(self.cp["integrity_sha256"], m._integrity(self.cp))
        changed = deepcopy(self.cp); changed["physical_stop_proven"] = True
        self.assertNotEqual(changed["integrity_sha256"], m._integrity(changed))

    def test_canonical_sources_and_artifacts_are_current_and_finite(self):
        summary = json.loads((OUT / "summary.json").read_text())
        self.assertEqual(summary["model_sha256"], m._sha(Path(m.__file__)))
        self.assertEqual(summary["scenario_sha256"], m._sha(SCENARIO))
        self.assertTrue(all(summary["acceptance"].values()))
        for path in OUT.glob("*.json"):
            json.loads(path.read_text(), parse_constant=lambda value: self.fail(f"nonfinite JSON in {path}: {value}"))


if __name__ == "__main__":
    unittest.main()
