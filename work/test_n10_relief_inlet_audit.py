import copy
import unittest
from work.audit_n10_relief_inlet import audit_samples


class Audit(unittest.TestCase):
    def fixture(self):
        g=dict(gamma=1.4,reservoir_volume=.00005,dead_volume=.00014,piston_area=.01,ambient_pressure=100000.)
        supply=dict(caliper=g,count=1);y=[0.]*17
        y[3]=800000*g['reservoir_volume']/.4
        y[6]=700000*g['dead_volume']/.4
        row=dict(time_s=1.,state=y,manifold_pressure_Pa=800000.,calipers=[dict(chamber_pressure_Pa=700000.)])
        return supply,row

    def test_inlet_failure_not_hidden_by_chamber(self):
        p,row=self.fixture();r=audit_samples([row],p)
        self.assertFalse(r['sampled_pressure_boundary_clear'])
        self.assertEqual(r['first_observed_exceedance']['channels'],[0])

    def test_clear_samples_not_continuous_proof(self):
        p,row=self.fixture();row['state'][3]*=.9;row['manifold_pressure_Pa']*=.9
        r=audit_samples([row],p);self.assertTrue(r['sampled_pressure_boundary_clear'])
        self.assertFalse(r['continuous_pressure_envelope_qualified'])

    def test_bad_data_rejected(self):
        p,row=self.fixture()
        for key in ('state','manifold_pressure_Pa'):
            bad=copy.deepcopy(row)
            if key=='state':bad[key][3]=float('nan')
            else:bad[key]+=1
            with self.assertRaises(ValueError):audit_samples([bad],p)
        with self.assertRaises(ValueError):audit_samples([row,row],p)
        with self.assertRaises(ValueError):audit_samples([],p)


if __name__=='__main__':unittest.main()
