import math,unittest
from scripts import n10_pneumatic as gas,n10_viscous_restriction as a


class Tests(unittest.TestCase):
    def flow(self,gap,*,mu=1.85e-5,length=.001,count=1):
        p=gas.Parameters();up=101325.+gap;area=count*1e-6
        inviscid=gas.mass_flow(p,up,298.15,101325.,area)
        flow=a.blend(inviscid,area_m2=area,upstream_Pa=up,downstream_Pa=101325.,temperature_K=298.15,gas_constant=p.gas_constant,
            viscosity_Pa_s=mu,length_m=length,discharge_coefficient=.7,parallel_paths=count)
        return flow,inviscid

    def test_independent_creeping_flow_limit(self):
        for length in (0.,.0001,.001,.01):
            gap=1e-6;flow,_=self.flow(gap,length=length);radius=math.sqrt(1e-6/(.7*math.pi))
            density=(101325.+gap)/(287.05*298.15)
            actual_gap=(101325.+gap)-101325.
            expected=density*actual_gap/(3*1.85e-5/radius**3+8*1.85e-5*length/(math.pi*radius**4))
            self.assertAlmostEqual(flow/expected,1.,delta=1e-4)

    def test_inviscid_limit_and_pressure_loss_identity(self):
        for gap in (1e-6,.01,1.,100.,1e4,5e5):
            no_viscosity,old=self.flow(gap,mu=0.)
            self.assertEqual(no_viscosity,old)
            flow,old=self.flow(gap);r=math.sqrt(1e-6/(.7*math.pi));rho=(101325.+gap)/(287.05*298.15)
            resistance=(3*1.85e-5/r**3+8*1.85e-5*.001/(math.pi*r**4))/rho
            self.assertAlmostEqual(resistance*flow+((101325.+gap)-101325.)*(flow/old)**2,(101325.+gap)-101325.,delta=max(1e-15,gap*1e-14))
            self.assertGreater(flow,0.);self.assertLess(flow,old)
        flow,old=self.flow(5e5);self.assertLess(abs(flow/old-1.),.01)

    def test_parallel_scaling_and_monotonicity(self):
        for count in (2,3,4):
            for gap in (1e-6,.1,1e4):self.assertAlmostEqual(self.flow(gap,count=count)[0]/self.flow(gap)[0],count,delta=1e-13)
        values=[self.flow(x)[0] for x in (math.ulp(101325.),1e-8,1e-6,1e-4,.01,1.,100.,1e4)]
        self.assertGreater(values[0],0.);self.assertTrue(all(x<y for x,y in zip(values,values[1:])))
        self.assertEqual(self.flow(0.)[0],0.)

    def test_invalid_geometry_rejected(self):
        for kwargs in ({'mu':-1.},{'length':-1.},{'count':True},{'count':5}):
            with self.assertRaises(ValueError):self.flow(1.,**kwargs)


if __name__=='__main__':unittest.main()
