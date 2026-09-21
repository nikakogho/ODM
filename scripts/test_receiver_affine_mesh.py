import copy,json
from pathlib import Path
import unittest
import numpy as np
from scripts import receiver_affine_mesh as mesh


class Tests(unittest.TestCase):
    def test_affine_midpoint_oracle_and_mean(self):
        for n in (2,8,16):
            for count in (3,17,32):
                center=np.array([1.,2.,3.]);slope=np.array([.1,-.2,.3])
                a=center+((np.arange(n)+.5)/n-.5)[:,None]*slope
                out,_=mesh.affine_samples(a,count)
                np.testing.assert_allclose(out,center+((np.arange(count)+.5)/count-.5)[:,None]*slope,atol=1e-14)
                np.testing.assert_allclose(out.mean(axis=0),center,atol=1e-14)

    def test_nonaffine_and_invalid_counts_refused(self):
        for values,count in (([[0,1,0],[0,2,0],[0,1,0]],8),([[0,1,0]]*2,True),
                             ([[0,1,0]]*2,513),([[0,float('nan'),0]]*2,4)):
            with self.assertRaises(ValueError):mesh.affine_samples(values,count)

    def fixture(self):
        folder=Path(__file__).resolve().parents[1]/'work/r30-initial-parameter-checks-v4'
        return [json.loads((folder/f'tilted_equipment_compact-{suffix}.json').read_text()) for suffix in ('design','initial')]

    def test_actual_input_preserves_noncable_data_and_closure(self):
        design,doc=self.fixture();before=copy.deepcopy((design,doc))
        new_design,new_doc,report=mesh.refine(design,doc,32)
        self.assertEqual((design,doc),before)
        self.assertLess(report['construction']['cable_closure_m'],1e-12)
        for key in doc['values']:
            if key not in ('cable_gradients','cable_material_velocity_m_s'):
                self.assertEqual(new_doc['values'][key],doc['values'][key])
        self.assertEqual(new_doc['command'],doc['command'])
        restored=copy.deepcopy(new_design['person_design']['model'])
        restored['drive']['mechanical']['cells']=16
        self.assertEqual(restored,design['person_design']['model'])

    def test_measured_data_and_coarsening_refused(self):
        design,doc=self.fixture()
        for count in (8,16,True,513):
            with self.assertRaises(ValueError):mesh.refine(design,doc,count)
        doc['provenance']['cable_gradients']['status']='measured'
        with self.assertRaises(ValueError):mesh.refine(design,doc,32)


if __name__=='__main__':unittest.main()
