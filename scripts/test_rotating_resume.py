import unittest
import tempfile,json
from pathlib import Path
from dataclasses import asdict
from scripts.resume_rotating_lifecycle import load
from experiments import variational_capture as c
from experiments import variational_winding as w,variational_electrical as d,variational_hybrid as h,variational_environment as e,variational_supervisor as supervisor
from experiments.run_rotating_lifecycle import sources
from work.material_runtime import controller
from simulation.src.odm_sim.r30_winding_inputs import reference


class ResumeTests(unittest.TestCase):
    def test_saved_complete_state_resumes_deterministically(self):
        m=d.Model(w.Model(ea=100.),d.electrical.from_inputs(reference()));base=e.Environment(m.mechanical);r=c.Receiver();s=c.State(h.State(d.initial(m)));params=controller.Parameters();clock=supervisor.State()
        report=dict(source_manifest=sources(),model=asdict(m),environment=asdict(base),receiver=asdict(r),final_state=asdict(s),controller_parameters=asdict(params),controller=asdict(clock.feedback),supervisor=asdict(clock),controller_period=.001,energy_reference=c.accounted(m,base,r,s))
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'state.json';path.write_text(json.dumps(report));loaded=load(path)
            self.assertEqual(s,loaded[4]);self.assertEqual(m,loaded[1]);self.assertEqual(base,loaded[2])
            a=c.step(m,base,r,s,1e-5,clutch_capacity=10.,request=-100.)
            b=c.step(loaded[1],loaded[2],loaded[3],loaded[4],1e-5,clutch_capacity=10.,request=-100.)
            self.assertEqual(a,b)
            for fault in ('mechanical_copy','orphan_failure','clock','extra_state','fracture_boolean'):
                bad=json.loads(json.dumps(report))
                if fault=='mechanical_copy':bad['environment']['mechanical']['dry_mass']=1.
                elif fault=='orphan_failure':bad['final_state']['failed']=True
                elif fault=='clock':bad['supervisor']['next_tick']=100
                elif fault=='extra_state':bad['final_state']['invented']=1
                else:bad['final_state']['fracture_heat']=True
                path.write_text(json.dumps(bad))
                with self.subTest(fault=fault),self.assertRaises(ValueError):load(path)


if __name__=='__main__':unittest.main()
