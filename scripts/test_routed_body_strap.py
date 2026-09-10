import unittest
from dataclasses import replace
import numpy as np
from scripts import body_winding_join as j,articulated_body as b,body_drive_join as d,body_hybrid_restart as restart,body_hybrid_join as h
from experiments import variational_winding as w
from simulation.src.odm_sim.r30_winding_inputs import reference


class RoutedTests(unittest.TestCase):
    def model(self):
        person=b.Model((b.Segment(-1,120.,(8.,10.,8.)),),gravity=(0.,0.,0.));strap=j.RoutedStrap((0.,0.,0.),0,(.35,.12,.04),.6,100.,2.,0,.2,.05)
        return j.Model(w.Model(cells=1,ea=100.,dry_mass=40.),person,routed_straps=(strap,))

    def test_reciprocal_routed_forces_match_energy_gradient(self):
        m=self.model();m=replace(m,routed_straps=tuple(replace(s,damping=0.) for s in m.routed_straps));q,v=j.initial(m,person_position=(.4,-.1,0.));force,heat,u,*_=j.environment(m,q,v);gradient=np.zeros(m.size)
        for i in range(m.size):
            delta=np.zeros(m.size);delta[i]=1e-6;gradient[i]=-(j.environment(m,q+delta,v)[2]-j.environment(m,q-delta,v)[2])/2e-6
        np.testing.assert_allclose(force,gradient,atol=1e-8,rtol=0.)
        row=j.evaluate(m,q,v);rate=j.evaluate(m,q,np.linalg.solve(row['mass'],force));np.testing.assert_allclose(rate['momentum'],0.,atol=1e-10);np.testing.assert_allclose(rate['angular_momentum'],0.,atol=1e-10)

    def test_frictionless_band_pressure_and_unloading_passivity(self):
        m=self.model();q,v=j.initial(m,person_position=(.4,-.1,0.));row=j.evaluate(m,q,v)['routed_straps'][0];self.assertGreater(row['contact_angle'],0.);self.assertAlmostEqual(row['pressure_pa'],row['load']/(.2*.05))
        for speed in (-10.,10.):
            v[0]=speed;self.assertGreaterEqual(j.environment(m,q,v)[1],0.)

    def test_actual_current_route_refinement_energy_and_restart(self):
        mm=self.model();m=d.Model(mm,d.d.electrical.from_inputs(reference()));s=d.initial(m,mode='clutch',person_position=(.4,-.1,0.));energy=d.accounted(m,s);ends=[]
        for count,dt in ((10,1e-5),(20,5e-6)):
            end=s
            for _ in range(count):end=d.step(m,end,dt,request=-10.)
            self.assertLess(abs(d.accounted(m,end)-energy),1e-7);ends.append(end)
        np.testing.assert_allclose(ends[0].v,ends[1].v,atol=1e-7,rtol=0.)
        hybrid=h.State(ends[0],modes=(0,2));schedule=[dict(time=0.,request=-10.,clutch_capacity=10.,brake_capacity=0.,isolated=False)];packet=restart.pack(m,hybrid,schedule,1e-5,energy);restored,*_=restart.unpack(m,restart.common.canonical(packet));self.assertEqual(restored,hybrid)

    def test_geometry_conflicts_and_inside_endpoints_fail_explicitly(self):
        m=self.model();q,v=j.initial(m,person_position=(.4,-.1,0.));bad=replace(m,routed_straps=(replace(m.routed_straps[0],body_point=(0.,0.,0.)),))
        with self.assertRaises(ValueError):j.evaluate(bad,q,v)
        contact=j.contact.Contact(0,(.2,.3,.15),(0.,1.,0.),-1.,1000.,0.,.01)
        with self.assertRaises(ValueError):replace(m,contacts=(contact,))


if __name__=='__main__':unittest.main()
