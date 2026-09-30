from dataclasses import replace
import unittest
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_pneumatic as gas
from work import n10_bidirectional_inlet as b


class Tests(unittest.TestCase):
    def datum(self,pr,pc,tr=298.15,tc=330.):
        p=replace(gas.Parameters(),flow_viscosity_Pa_s=1.85e-5)
        y=gas.initial(p,0.);y[4:6]=0.
        y[0]=pr*p.reservoir_volume/(p.gas_constant*tr);y[1]=pr*p.reservoir_volume/(p.gamma-1)
        y[2]=pc*p.dead_volume/(p.gas_constant*tc);y[3]=pc*p.dead_volume/(p.gamma-1)
        return p,y

    def test_forward_law_is_unchanged_and_closed_reverse_is_blocked(self):
        for pr,pc in ((700000.,600000.),(600000.,600000.),(500000.,600000.)):
            p,y=self.datum(pr,pc)
            for opening in (0.,.3,1.):
                c=gas.Control(release=True);old,meta=gas.evaluate(p,y,c,flow_fractions=(opening,0.))
                new,detail=b.evaluate(gas.evaluate,p,y,c,flow_fractions=(opening,0.))
                if pr>=pc or opening==0:np.testing.assert_array_equal(new,old)
                else:self.assertLess(detail['supply_flow_kg_s'],0.)

    def test_reverse_uses_actual_upstream_temperature_and_conserves_exchange(self):
        rng=np.random.default_rng(10)
        for _ in range(100):
            p,y=self.datum(200000.,float(rng.uniform(300000.,700000.)),tc=float(rng.uniform(260.,380.)))
            c=gas.Control(release=True);old,_=gas.evaluate(p,y,c,flow_fractions=(1.,0.))
            new,meta=b.evaluate(gas.evaluate,p,y,c,flow_fractions=(1.,0.));delta=new-old
            flow=meta['supply_flow_kg_s'];tc=gas.gas(p,y)[3]
            self.assertLess(flow,0.);self.assertAlmostEqual(delta[0]+delta[2],0.)
            self.assertAlmostEqual(delta[1]+delta[3],0.,places=11)
            self.assertAlmostEqual(delta[3],flow*p.cp*tc,places=10)
            np.testing.assert_array_equal(new[4:],old[4:])

    def test_stuck_open_power_loss_and_bad_fraction(self):
        p,y=self.datum(200000.,600000.)
        c=gas.Control(release=False,powered=False,supply_stuck_open=True)
        _,r=b.evaluate(gas.evaluate,p,y,c,flow_fractions=(0.,0.))
        self.assertLess(r['supply_flow_kg_s'],0.)
        with self.assertRaises(ValueError):b.evaluate(gas.evaluate,p,y,c,flow_fractions=(-1.,0.))

    def test_closed_pair_reverse_transfer_conserves_mass_energy_and_entropy(self):
        p,y=self.datum(200000.,600000.,tr=280.,tc=350.)
        p=replace(p,reservoir_conductance=0.,chamber_conductance=0.,vent_area=0.)
        c=gas.Control(release=True);runs=[];grid=np.linspace(0.,2.,201)
        # Fixed-volume supported reference: piston constraint does zero work.
        def rhs(t,z):
            full=y.copy();full[:4]=z
            r,_=b.evaluate(gas.evaluate,p,full,c,flow_fractions=(1.,0.))
            return r[:4]
        def jac(t,z):
            columns=[]
            for k,h in enumerate(1e-7*np.maximum(abs(z),[.001,1.,.001,1.])):
                plus=z.copy();minus=z.copy();plus[k]+=h;minus[k]-=h
                columns.append((rhs(t,plus)-rhs(t,minus))/(2*h))
            return np.column_stack(columns)
        def entropy(z):
            return sum(m*(p.cv*np.log(u/(m*p.cv))-p.gas_constant*np.log(m/volume))
                for m,u,volume in ((z[0],z[1],p.reservoir_volume),(z[2],z[3],p.dead_volume)))
        for tolerance,step in ((1e-8,.01),(1e-9,.005)):
            s=solve_ivp(rhs,(0.,2.),y[:4],method='Radau',jac=jac,rtol=tolerance,atol=tolerance*1e-3,max_step=step,t_eval=grid)
            self.assertTrue(s.success);runs.append(s.y)
            np.testing.assert_allclose(s.y[0]+s.y[2],y[0]+y[2],rtol=0.,atol=1e-12)
            np.testing.assert_allclose(s.y[1]+s.y[3],y[1]+y[3],rtol=0.,atol=1e-8)
            self.assertGreater(s.y[0,-1],y[0]);self.assertLess(s.y[2,-1],y[2])
            entropies=np.array([entropy(z) for z in s.y.T])
            self.assertGreater(entropies[-1],entropies[0]);self.assertGreaterEqual(min(np.diff(entropies)),-1e-10)
        np.testing.assert_allclose(runs[0],runs[1],rtol=1e-7,atol=1e-7)


if __name__=='__main__':unittest.main()
