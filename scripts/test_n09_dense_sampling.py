import unittest
import numpy as np
from scripts import n05_supported as f,n05_stiff_interval as stiff


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m,cls.e,cls.s,cls.fixed,_=f.initial()

    def test_observation_does_not_change_solution(self):
        kwargs=dict(fixed=self.fixed,request=-1000.,tolerance=1e-9)
        plain,r0=stiff.advance(self.m,self.e,self.s,.002,**kwargs)
        samples=[]
        sampled,r1=stiff.advance(self.m,self.e,self.s,.002,**kwargs,
            sample_times=(0.,.001,.002),on_sample=samples.append)
        self.assertEqual(plain,sampled)
        self.assertEqual(r0['nfev'],r1['nfev'])
        self.assertEqual(len(samples),3);self.assertEqual(samples[-1],sampled)
        middle,_=stiff.advance(self.m,self.e,self.s,.001,**kwargs)
        for name in ('q','v','circuit'):
            np.testing.assert_allclose(getattr(samples[1].drive,name),getattr(middle.drive,name),atol=2e-7,rtol=0)

    def test_no_samples_past_terminal_event(self):
        samples=[]
        end,row=stiff.advance(self.m,self.e,self.s,.003,fixed=self.fixed,request=-1000.,
            state_events=(('clock_root',lambda s:s.time-.0015,1),),
            sample_times=(0.,.001,.002,.003),on_sample=samples.append)
        self.assertEqual(row['event'],'clock_root');self.assertAlmostEqual(end.drive.time,.0015)
        self.assertEqual([s.drive.time for s in samples],[0.,.001])

    def test_invalid_sampling_contract(self):
        for times in ((-.001,),(.004,),(float('nan'),),(.001,.001),(.002,.001),((.001,),)):
            with self.assertRaises(ValueError):
                stiff.advance(self.m,self.e,self.s,.003,sample_times=times,on_sample=lambda s:None)
        with self.assertRaises(ValueError):stiff.advance(self.m,self.e,self.s,.003,sample_times=(.001,))

    def test_bdf_matches_radau_without_loosening_heat_gate(self):
        kwargs=dict(fixed=self.fixed,request=-1000.,tolerance=1e-9,maximum_step=.0001)
        radau,_=stiff.advance(self.m,self.e,self.s,.001,**kwargs)
        bdf,row=stiff.advance(self.m,self.e,self.s,.001,method='BDF',**kwargs)
        for name in ('q','v','circuit'):
            np.testing.assert_allclose(getattr(radau.drive,name),getattr(bdf.drive,name),atol=2e-6,rtol=0)
        self.assertLess(row['heat_quadrature_correction_J'],1e-8)
        self.assertLess(abs(row['energy_error_J']),1e-6)


if __name__=='__main__':unittest.main()
