"""Adversarial per-unit screen comparisons and reused physical Jacobian."""
import copy,unittest
import numpy as np
from work import n10_wall_charging_screen as screen


class Tests(unittest.TestCase):
    def row(self):
        p=screen.parameters(screen.CASES[0]);y=screen.bank.initial(p,[0.]*4)
        return dict(failure=None,energy_error_J=0.,mass_error_kg=0.,peak_sampled_gas_K=[300.]*6,phases=[dict(end=1.,state=y.tolist())])

    def test_unit_aware_comparison_rejects_corruption(self):
        a=self.row();self.assertTrue(all(screen.compare(a,copy.deepcopy(a)).values()))
        p=screen.parameters(screen.CASES[0])
        for index,delta in ((0,1e-6),(7,1e-5),(8,.001),(4,.001),(p.valve_end+1,1e-6),(p.wall_start,.1),(p.wall_start+2,.1)):
            b=copy.deepcopy(a);b['phases'][0]['state'][index]+=delta
            with self.subTest(index=index):self.assertFalse(all(screen.compare(a,b).values()))
        for field,value in (('failure','pressure'),('energy_error_J',1e-4),('mass_error_kg',1e-9),('peak_sampled_gas_K',[300.1]*6)):
            b=copy.deepcopy(a);b[field]=value
            with self.subTest(field=field):self.assertFalse(all(screen.compare(a,b).values()))

    def test_parameter_restriction_changes_healthy_and_fault_area(self):
        a=screen.parameters(screen.CASES[0]);b=screen.parameters(screen.CASES[4])
        self.assertAlmostEqual(a.supply.regulator_area/b.supply.regulator_area,10.)
        y=screen.bank.initial(a,[0.]*4);y[4]=1.;controls=(screen.bank.supply.gas.Control(),)*4
        flows=[]
        for fault in ('healthy','open'):
            _,ma=screen.bank.evaluate(a,y,controls,50.,[0.]*4,fault)
            _,mb=screen.bank.evaluate(b,y,controls,50.,[0.]*4,fault)
            # Effective flow is NOT exactly proportional to area: the owned
            # viscous access/tube resistance changes with pore radius too.
            self.assertGreater(ma['regulator_flow_kg_s'],mb['regulator_flow_kg_s'])
            self.assertGreater(mb['regulator_flow_kg_s'],0.)
            flows.append((ma['regulator_flow_kg_s'],mb['regulator_flow_kg_s']))
        self.assertEqual(flows[0],flows[1])

    def test_jacobian_direction_uses_same_rhs_not_modified_physics(self):
        p=screen.parameters(screen.CASES[2]);y=screen.bank.initial(p,[0.]*4)
        # Interior smooth state, avoiding valve/relief clipping and pad roots.
        y[4]=.4;y[2:4]*=5.;y[p.valve_end]=.2
        for i in range(4):
            y[7+8*i]=.001;y[8+8*i]=.001;y[p.air_size+3*i:p.air_size+3*i+2]=[.4,.3]
        c=(screen.bank.supply.gas.Control(release=True),)*4
        rhs=lambda t,z:screen.bank.evaluate(p,z,c,50.,[0.]*4)[0]
        J=screen.jacobian(rhs,0.,y,p);direction=np.random.default_rng(40).normal(size=p.size)*screen.scales(p)
        eps=1e-8;expected=(rhs(0,y+eps*direction)-rhs(0,y-eps*direction))/(2*eps)
        np.testing.assert_allclose(J@direction,expected,rtol=2e-5,atol=2e-4)


if __name__=='__main__':unittest.main()
