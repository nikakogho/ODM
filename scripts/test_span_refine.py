"""Read the frozen results and optional full traces. Never advance an integration."""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from scripts import span_refine as model


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(model.PROTOCOL.with_name("summary.json").read_bytes())
        cls.rows = cls.data["rows"]
        control, nominal, previous = (json.loads((model.ROOT/name).read_bytes())
                                      for name in model.PLAN["references"])
        cls.previous = previous
        cls.old = {(110,0):control["row"]}
        cls.old.update({(120,0): r for r in nominal["rows"] if r["kg"]==120 and r["dt_s"]==.00025})
        cls.old.update({(r["kg"],1):r for r in previous["rows"] if r["dt_s"]==.00025 and r["sign"]==1})

    def test_sources_and_grid(self):
        self.assertTrue(self.data["sources_unchanged"])
        for name, expected in self.data["hashes"].items():
            self.assertEqual(sha256((model.ROOT/name).read_bytes()).hexdigest(), expected)
        self.assertEqual([(r["kg"],r["sign"],r["dt_s"]) for r in self.rows], model.GRID)
        self.assertEqual(len(self.rows),4)
        self.assertFalse(self.previous["verified"])
        self.assertEqual(sum(not r["checks"]["reconstruction"] for r in self.previous["rows"]),6)

    def test_exact_preparation_and_prefix(self):
        for r in self.rows:
            old = self.old[r["kg"], r["sign"]]
            control, = (c for c in self.rows if c["kg"]==r["kg"] and c["sign"]==0)
            for k in ("input_hash","initialization_hash","initial_frame_hash"):
                self.assertEqual(r[k], old[k])
                self.assertEqual(r[k], control[k])
            self.assertEqual(r["summary"]["row_audit"]["local_tips_m"],
                             old["summary"]["row_audit"]["local_tips_m"])
            self.assertEqual(r["prefix"], control["prefix"])
            self.assertEqual(r["prefix"]["count"],76)
            failed = {k for k,v in r["verification"].items() if not v}
            self.assertEqual(failed,{"trace"} if (r["kg"],r["sign"])==(120,1) else set())

    def test_stage_count_timing_and_impulse(self):
        for r in self.rows:
            summary = r["summary"]
            clock = summary["moment_audit"]
            steps = round(summary["elapsed_time_s"]/.000125)
            self.assertLessEqual(steps,96000)
            self.assertLess(r["elapsed_s"],600)
            for key in ("derivatives","evaluations","expected"):
                self.assertEqual(clock[key],5*steps+1)
            self.assertEqual(summary["row_audit"]["evaluations"],clock["derivatives"])
            self.assertLess(clock["clock_error_s"],1e-8)
            amplitude = r["sign"]*r["kg"]*9.80665*.025
            self.assertEqual(clock["peak_Nm"],amplitude)
            # The ramp has area half its duration, followed by the plateau.
            self.assertAlmostEqual(clock["impulse_Nms"],amplitude*(steps*.000125-2.),delta=1e-7)
            if not r["sign"]:
                self.assertEqual(clock["work_J"],0.)

    def test_terminal_alignment(self):
        for r in self.rows:
            if (r["kg"],r["sign"]) == (120,1):
                self.assertNotIn("alignment", r)
                self.assertEqual(r["alignment_error"], "Sampled states disagree")
                continue
            a = r["alignment"]
            self.assertEqual(a["frames_hash"], r["trace"]["frames"])
            self.assertEqual(a["trajectory_hash"], r["trace"]["samples"])
            self.assertEqual(a["trajectory_hash"], r["trajectory_hash"])
            self.assertLess(a["max_error_N"],1e-8)
            steps = round(r["summary"]["elapsed_time_s"]/.000125)
            grid, extra = divmod(steps,160)
            at_end = r["summary"]["completed"]
            self.assertEqual(a["paired"],grid+1+int(at_end and extra!=0))
            expected = "duplicate" if not extra else ("paired" if at_end else "unsampled_fault")
            self.assertEqual(a["kind"],expected)
            self.assertEqual(a["terminal_sensor_available"],expected!="unsampled_fault")
            self.assertAlmostEqual(a["gap_s"],0 if at_end else extra*.000125,delta=1e-10)

    def test_energy_and_outcome_are_separate(self):
        for r, pair in zip(self.rows, self.data["comparisons"], strict=True):
            old = self.old[r["kg"],r["sign"]]
            self.assertEqual(model.compare(old,r),pair)
            self.assertEqual(old["dt_s"],2*r["dt_s"])
            for key in ("terminal_state","fault_code"):
                self.assertEqual(r["summary"][key],old["summary"][key])
            for case in (old,r):
                for key, limit in (("maximum_body_residual_j",.001),("maximum_rotor_residual_j",1e-8),
                                   ("maximum_interface_mismatch_j",.02)):
                    self.assertTrue(0<=case["energy"][key]<=limit)
            self.assertLessEqual(pair["rise_difference_m"],.002)
            self.assertLessEqual(pair["peak_difference_n"],2)
            self.assertTrue(pair["agreement"])
            self.assertEqual(r["checks"]["mission"],not r["sign"])
            self.assertEqual(r["checks"]["both_loaded"],not r["sign"])
            self.assertEqual(r["checks"]["row_share"],not r["sign"])
            self.assertEqual(r["checks"]["utilization"],not r["sign"])
            self.assertEqual(r["summary"]["wall_support_lost_during_ascent"],bool(r["sign"]))
            self.assertEqual(pair["both_missions_passed"],not r["sign"])
            self.assertEqual(pair["tilt_s"],pair["reference_tilt_s"])
            if r["verification"]["trace"]:
                self.assertEqual(pair["lower_zero_s"],pair["reference_lower_zero_s"])
            else:
                self.assertIsNone(pair["lower_zero_s"])
                self.assertEqual(pair["reference_lower_zero_s"],2.18)
        self.assertFalse(self.data["numerical_agreement"])
        self.assertFalse(self.data["both_positive_missions_passed"])

    @unittest.skipUnless((model.TRACES/"receipts.json").is_file(), "Local full traces unavailable")
    def test_observed_120kg_mismatch(self):
        """Post-run diagnosis only. Keep the original rejection and every saved value."""
        row, = (r for r in self.rows if (r["kg"],r["sign"])==(120,1))
        file = model.TRACES / row["trace"]["file"]
        payload = file.read_bytes()
        self.assertEqual(sha256(payload).hexdigest(),row["trace"]["sha256"])
        raw = json.loads(payload)
        self.assertEqual(model.digest(raw["frames"]),row["trace"]["frames"])
        self.assertEqual(model.digest(raw["samples"]),row["trace"]["samples"])
        with self.assertRaisesRegex(ValueError, "Sampled states disagree"):
            model.frame_audit.classify(raw)
        frames, samples = raw["frames"], raw["samples"][1:]
        self.assertEqual((len(frames),len(samples)), (395,394))
        discrepancies, unloaded = [], []
        tips = row["summary"]["row_audit"]["local_tips_m"]
        law = model.study.span_replay.contact_law()
        for i,(f,s) in enumerate(zip(frames[:-1],samples,strict=True)):
            self.assertEqual(f["elapsed_s"],s["elapsed_i2_2c_s"])
            self.assertAlmostEqual(f["elapsed_s"],i*.02,delta=1e-12)
            self.assertEqual(f["absolute_s"],s["absolute_time_s"])
            for key in ("com_m","com_velocity_m_per_s"):
                self.assertEqual(f[key],s[key])
            if f["fault"] != s["fault_code"]:
                discrepancies.append((i,f["elapsed_s"],f["phase"],f["fault"],s["supervisor_state"],s["fault_code"]))
            lo,hi = model.study.span_replay.contacts(f["body_state_26"],tips,law)
            self.assertEqual(lo[1]+hi[1],s["wall_normal_n"])
            if lo[1]==0:
                unloaded.append(f["elapsed_s"])
        self.assertEqual(discrepancies,[(200,4.,"ASCENT","NONE","FAULT_STOP","BODY_TILT_LIMIT")])
        for i, phase, fault in ((199,"ASCENT","NONE"),(201,"FAULT_STOP","BODY_TILT_LIMIT")):
            self.assertEqual((frames[i]["phase"],frames[i]["fault"]),(phase,fault))
            self.assertEqual((samples[i]["supervisor_state"],samples[i]["fault_code"]),(phase,fault))
        self.assertEqual(unloaded[0],2.18)
        self.assertAlmostEqual(frames[-1]["elapsed_s"]-samples[-1]["elapsed_i2_2c_s"],.003625)
        self.assertEqual(frames[-1]["com_m"],raw["summary"]["final_com_m"])
        self.assertAlmostEqual(frames[-1]["elapsed_s"],raw["summary"]["elapsed_time_s"])

    @unittest.skipUnless((model.TRACES/"receipts.json").is_file() and model.study.span_replay.TRACES.is_dir(),
                         "Local full traces unavailable")
    def test_local_reaudit_and_rejection(self):
        self.assertEqual(model.report(),self.data)
        row = self.rows[0]
        raw = json.loads((model.TRACES/row["trace"]["file"]).read_bytes())
        tips = row["summary"]["row_audit"]["local_tips_m"]
        missing = deepcopy(raw)
        missing["samples"].pop(10)
        with self.assertRaises(ValueError):
            model.trace_check(missing,tips)
        raw["samples"][10]["wall_normal_n"] += 1
        self.assertGreater(model.trace_check(raw,tips)["max_error_N"],.99)


if __name__ == "__main__":
    unittest.main()
