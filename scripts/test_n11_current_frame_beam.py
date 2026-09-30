import contextlib,io,json,tempfile,unittest
from pathlib import Path
import numpy as np
from work import n11_current_frame_beam as screen


class Tests(unittest.TestCase):
    def test_actual_load_resultants_and_linear_threefold_response(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            output=Path(tmp)/'result';screen.run(Path('work/n11-current-suspension-v4'),output)
            r=json.loads((output/'summary.json').read_bytes())
        self.assertTrue(r['no_hidden_clamp_couple']);self.assertLess(max(abs(x) for x in r['applied_moment_about_pickup_Nm']),1e-6)
        self.assertFalse(r['complete_frame_qualified']);self.assertFalse(r['finite_material_or_joint_rating'])
        low,high=r['cases']['1.0'],r['cases']['3.0']
        for key in ('maximum_displacement_m','maximum_von_mises_pa'):
            self.assertAlmostEqual(high[key]/low[key],3.,places=9)
        for case in (low,high):self.assertLess(case['maximum_free_dof_residual'],1e-6)

    def test_offset_pickup_cannot_hide_a_clamp_moment(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            tmp=Path(tmp);source=tmp/'input';source.mkdir()
            for name in ('input','summary'):
                r=json.loads((Path('work/n11-current-suspension-v4')/(name+'.json')).read_bytes())
                if name=='summary':
                    old=np.array(r['pickup_assembly_m']);r['pickup_assembly_m'][2]+=.01
                    for member in r['frame_members']:
                        for point in ('start_m','end_m'):
                            if np.linalg.norm(np.array(member[point])-old)<1e-10:member[point][2]+=.01
                (source/(name+'.json')).write_text(json.dumps(r),encoding='utf-8')
            output=tmp/'result';screen.run(source,output);r=json.loads((output/'summary.json').read_bytes())
        self.assertFalse(r['no_hidden_clamp_couple']);self.assertGreater(abs(r['applied_moment_about_pickup_Nm'][0]),10.)


if __name__=='__main__':unittest.main()
