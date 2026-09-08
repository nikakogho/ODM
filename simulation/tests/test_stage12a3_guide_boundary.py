import math
import unittest
from simulation.src.odm_sim import stage12a3_guide_boundary as g


def spans(n=16,stretch=1.03,v=0):
    return (g.a.State(0,.5,(stretch,)*n,(v,)*n,-.5*stretch),
            g.a.State(.5,1,(stretch,)*n,(v,)*n,0))


class GuideTests(unittest.TestCase):
    def test_characteristic_and_constraint(self):
        m=g.a.Material()
        for normal in (-1,1):
            for w in (-.2,0,.2):
                l,v=g.boundary(m,(1.05,.1),normal=normal,w=w)
                self.assertAlmostEqual(v+w*l,0,places=13)
                self.assertAlmostEqual(v-normal*m.c*(l-1),.1-normal*m.c*.05,places=12)

    def test_static_corner_load(self):
        l,r=spans(); _,_,row=g.step(g.a.Material(),l,r,dt=.0001,new_cut=.5)
        for a,b in zip(row['guide_force_on_cable'],(3,-3,0)): self.assertAlmostEqual(a,b,places=12)
        self.assertAlmostEqual(row['required_guide_power'],0,places=12)

    def test_uniform_flow_turn_includes_inertia(self):
        # w=-.2, cable velocity=.206; rho*q*v=.00824 N.
        l,r=spans(v=.206)
        _,_,row=g.step(g.a.Material(),l,r,dt=.0001,new_cut=.5-.2*.0001)
        self.assertAlmostEqual(row['guide_force_on_cable'][0],3-.00824,places=10)
        self.assertAlmostEqual(row['guide_force_on_cable'][1],-3+.00824,places=10)
        self.assertAlmostEqual(row['required_guide_power'],0,places=10)

    def test_motion_does_not_move_guide(self):
        l,r=spans(); maximum=0.
        for tick in range(300):
            cut=.5+.0002*math.sin(2*math.pi*(tick+1)/300)
            l,r,row=g.step(g.a.Material(),l,r,dt=.0001,new_cut=cut)
            maximum=max(maximum,row['guide_position_error'])
            self.assertLess(row['momentum_residual'],1e-12)
            self.assertLess(abs(row['external_work']-row['energy_change']-row['numerical_energy_defect']),1e-12)
        self.assertLess(maximum,1e-12)

    def test_required_work_not_assumed_zero(self):
        l,r=spans(); _,_,row=g.step(g.a.Material(),l,r,dt=.0001,new_cut=.50001)
        self.assertGreater(abs(row['required_guide_power']),1e-4)
        self.assertFalse(row['passive_guide_feasibility_verified'])

    def test_straight_uniform_static_no_reaction(self):
        l,r=spans(); _,_,row=g.step(g.a.Material(),l,r,dt=.0001,new_cut=.5,outlet_direction=(1,0,0))
        self.assertLess(g.p.norm(row['guide_force_on_cable']),1e-12)

    def test_out_of_scope_states_rejected(self):
        with self.assertRaises(g.a.EnergyError): g.boundary(g.a.Material(),(1.01,0),normal=1,w=100)
        with self.assertRaises(g.a.EnergyError): g.boundary(g.a.Material(),(.99,0),normal=-1,w=0)
        with self.assertRaises(g.a.EnergyError): g.boundary(g.a.Material(),(1.001,0),normal=1,w=1)
        l,r=spans()
        with self.assertRaises(g.a.EnergyError): g.step(g.a.Material(),l,r,dt=.0001,new_cut=.5,inlet_direction=(2,0,0))


if __name__=='__main__': unittest.main()
