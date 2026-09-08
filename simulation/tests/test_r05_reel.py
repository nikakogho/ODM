import unittest
from simulation.src.odm_sim import r05_reel as m


class ReelTests(unittest.TestCase):
    def test_geometry_and_integral_inertia(self):
        r=m.Reel()
        self.assertAlmostEqual(r.geometry(r.capacity)[0],r.flange)
        self.assertEqual(r.geometry(0),(r.core,r.core_inertia))
        length=20; n=1000; ds=length/n
        integral=sum(r.density*r.geometry((i+.5)*ds)[0]**2*ds for i in range(n))
        self.assertAlmostEqual(integral+r.core_inertia,r.geometry(length)[1],places=12)

    def test_free_payout_energy_flux(self):
        r=m.Reel(); s=m.State(20,10); initial=m.energy(r,s)
        for _ in range(100): s=m.step(r,s,0,.001)
        self.assertEqual(s.omega,10)
        self.assertGreater(s.advected_energy,0)
        self.assertAlmostEqual(initial,m.energy(r,s)+s.advected_energy,places=12)
        self.assertAlmostEqual(r.geometry(20)[1]*10,r.geometry(s.length)[1]*s.omega+s.advected_angular_momentum,places=12)

    def test_retrieval_energy_enters(self):
        r=m.Reel(); s=m.State(20,-10); initial=m.energy(r,s)
        for _ in range(100): s=m.step(r,s,0,.001)
        self.assertGreater(s.length,20); self.assertLess(s.advected_energy,0)
        self.assertAlmostEqual(initial,m.energy(r,s)+s.advected_energy,places=12)

    def test_empty_stop_and_inward_restart(self):
        r=m.Reel(); s=m.State(.001,10); initial=m.energy(r,s)
        t=m.step(r,s,0,.01)
        self.assertEqual(t.length,0); self.assertEqual(t.omega,0); self.assertEqual(t.stops,1)
        self.assertAlmostEqual(initial,t.impact_loss+t.advected_energy,places=10)
        u=m.step(r,t,-.01,.001)
        self.assertGreater(u.length,0); self.assertLess(u.omega,0)

    def test_full_stop_and_support_impulse(self):
        r=m.Reel(); s=m.State(r.capacity-.001,-10)
        t=m.step(r,s,-.01,.01)
        self.assertEqual(t.length,r.capacity); self.assertEqual(t.omega,0)
        self.assertGreater(t.stop_impulse,0)
        self.assertAlmostEqual(r.geometry(s.length)[1]*s.omega-.01*.01+t.stop_impulse,
                               r.geometry(t.length)[1]*t.omega+t.advected_angular_momentum,places=9)
        self.assertAlmostEqual(m.energy(r,s)+t.work,m.energy(r,t)+t.advected_energy+t.impact_loss,places=9)

    def test_invalid(self):
        r=m.Reel()
        with self.assertRaises(m.EnergyError): r.geometry(r.capacity+1)
        with self.assertRaises(m.EnergyError): m.Reel(packing=2)
        with self.assertRaises(m.EnergyError): m.step(r,m.State(20),0,-1)

    def test_outward_velocity_stops_even_if_torque_points_inward(self):
        r=m.Reel(); s=m.State(0,10)
        t=m.step(r,s,-.01,.001)
        self.assertEqual(t.stops,1); self.assertGreater(t.length,0)
        self.assertGreater(t.impact_loss,0)

    def test_crossing_not_hidden_by_reversal(self):
        r=m.Reel(); s=m.State(.00001,1)
        t=m.step(r,s,-.1,.03)
        self.assertEqual(t.stops,1); self.assertGreater(t.length,0)


if __name__=='__main__': unittest.main()
