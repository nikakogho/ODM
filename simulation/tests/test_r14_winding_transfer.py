from dataclasses import replace
import json
import unittest
from simulation.src.odm_sim import r14_transfer_1d as t
from simulation.src.odm_sim.r05_reel import Reel


class WindingTransferTests(unittest.TestCase):
    def parameters(self,**kwargs):
        return replace(t.Parameters(winding_width=.08,output_inertia=.0006),**kwargs)

    def test_geometry_matches_independent_reel_component(self):
        p=self.parameters()
        reel=Reel(core=p.radius,flange=p.winding_flange,width=p.winding_width,
                  diameter=p.winding_diameter,packing=p.winding_packing,
                  density=p.winding_density,core_inertia=p.output_inertia)
        for paid in (0,.1,1,3,12,24,25):
            r,j,derivative=t.geometry(p,paid)
            self.assertEqual((r,j),reel.geometry(p.available_length-paid))
            if 0<paid<25:
                numeric=(t.geometry(p,paid+1e-5)[0]-t.geometry(p,paid-1e-5)[0])/2e-5
                self.assertAlmostEqual(numeric,derivative,delta=1e-11)

    def test_material_energy_flux_and_drive_coordinate_on_free_payout(self):
        p=self.parameters(launch_peak_force=0,launch_tail_force=0,retrieval_tail_force=0)
        s=replace(t.initial(p),x=1.,paid=4.,u=2.,drive_u=-1.)
        radius=t.geometry(p,s.paid)[0]; omega=s.u/radius; drive_omega=s.drive_u/radius
        before=t.energy(p,s)
        for _ in range(1000): s=t.step(p,s)
        newradius=t.geometry(p,s.paid)[0]
        self.assertAlmostEqual(s.u/newradius,omega,delta=1e-9)
        self.assertAlmostEqual(s.drive_u/newradius,drive_omega,delta=1e-9)
        self.assertGreater(s.transported_energy,0)
        self.assertAlmostEqual(t.energy(p,s)+s.transported_energy,before,delta=1e-10)

    def test_retrieval_has_signed_incoming_material_energy(self):
        p=self.parameters(launch_peak_force=0,launch_tail_force=0,retrieval_tail_force=0)
        s=replace(t.initial(p),x=1.,paid=4.,u=-2.)
        before=t.energy(p,s)
        for _ in range(100): s=t.step(p,s)
        self.assertLess(s.transported_energy,0)
        self.assertAlmostEqual(t.energy(p,s)+s.transported_energy,before,delta=1e-10)

    def test_mass_inventory_is_constant(self):
        p=self.parameters()
        for paid in (.1,3.,24.9):
            stored_mass=(p.available_length-paid)*p.winding_density
            free_mass=paid*p.winding_density
            self.assertAlmostEqual(stored_mass+free_mass,p.available_length*p.winding_density)

    def test_invalid_packing_inventory_and_resolution(self):
        for changes in (dict(winding_packing=1.1),dict(winding_width=.001),dict(winding_flange=.031),dict(dt=.01)):
            with self.assertRaises(ValueError): self.parameters(**changes)
        p=self.parameters()
        for paid in (-1,26):
            with self.assertRaises(ValueError): t.geometry(p,paid)

    def test_restart_preserves_signed_flux_and_geometry(self):
        p=self.parameters(); s=t.initial(p)
        for _ in range(1000): s=t.step(p,s)
        doc=json.loads(json.dumps(t.snapshot(p,s))); b=t.restore(p,doc)
        self.assertEqual(t.step(p,s),t.step(p,b))
        with self.assertRaises(ValueError): t.restore(replace(p,winding_width=.09),doc)

    def test_disabled_winding_has_zero_material_flux(self):
        p=t.Parameters(); s=t.initial(p)
        for _ in range(100): s=t.step(p,s)
        self.assertEqual(s.transported_energy,0.)
        self.assertEqual(t.geometry(p,s.paid),(p.radius,p.output_inertia,0.))

if __name__=='__main__': unittest.main()
