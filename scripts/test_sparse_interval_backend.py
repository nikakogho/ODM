import unittest
from dataclasses import replace
import numpy as np
from scripts import sparse_interval_backend as c,supported_scenario_inputs as config


class SparseIntervalTests(unittest.TestCase):
    def test_colored_jacobian_matches_all_columns(self):
        rng=np.random.default_rng(554)
        for n in (4,8):
            data=config.example();data['mechanical']['cells']=n;m,s,_=config.initial(data);initial=np.array(s.physical);size=14+6*n
            # Deliberately nonzero transverse geometry/velocity and motor states.
            initial[:size+6]+=rng.normal(size=size+6)*1e-5
            active=np.arange(size+6)
            for caps in ((0.,0.),(1000.,0.),(0.,150.),(1000.,150.)):
                modes=c.h.drive.evaluate(m,initial,caps=caps)[1]['modes'];z=np.zeros(len(active))
                rhs=lambda delta:c.h.drive.evaluate(m,initial+np.r_[delta,np.zeros(11)],caps=caps,selected=modes,event_probe=True)[0][active]
                sparse=c.colored_jacobian(rhs,z,initial,active,n).toarray();dense=np.zeros_like(sparse)
                for j in active:
                    step=1e-6*max(1.,abs(initial[j]));d=z.copy();d[j]=step;dense[:,j]=(rhs(d)-rhs(-d))/(2*step)
                np.testing.assert_allclose(sparse,dense,rtol=1e-10,atol=1e-7)

    def test_fixed_brake_interval_comparison(self):
        data=config.example();data['mechanical']['cells']=8;m,s,_=config.initial(data)
        a,_=c.compiled.advance(m,s,.0002);b,report=c.advance(m,s,.0002)
        np.testing.assert_allclose(a.physical,b.physical,rtol=1e-9,atol=1e-7);self.assertEqual(a.modes,b.modes)
        self.assertLess(abs(report['energy_error']),1e-6)

    def test_groups_never_overlap_and_scale_boundedly(self):
        for n in (4,16,128):
            mask,groups=c.structure(n,tuple(range(14+6*n+6)))
            self.assertEqual(sorted(j for g in groups for j in g),list(range(len(mask))))
            for group in groups:self.assertLessEqual(int(mask[:,list(group)].sum(axis=1).max()),1)
            self.assertLessEqual(len(groups),50)


if __name__=='__main__':unittest.main()
