import unittest
from dataclasses import replace
import numpy as np
from scripts import n05_supported as f,n05_stiff_interval as stiff
a=f.a


class Tests(unittest.TestCase):
    def test_fresh_equilibrium_preserves_actual_rest_lengths(self):
        for mass in (60.,90.,120.):
            c=f.reference();c['input']['person']['mass_kg']=mass;m,e,s,fixed,info=f.initial(c)
            self.assertLess(info['equilibrium_force_residual_N'],1e-5)
            self.assertEqual([spring.rest for spring in e.springs[:-1]],[r['rest_m'] for r in c['input']['straps']])
            self.assertAlmostEqual(info['total_mass_kg'],mass+45.85401240400544)

    def test_impossible_initial_brake_not_projected_into_success(self):
        c=f.reference();c['brake_capacity_Nm']=1.
        with self.assertRaises(ValueError):f.initial(c)

    def test_guide_rejects_nonzero_held_velocity(self):
        m,e,s,fixed,info=f.initial();v=np.array(s.drive.v);v[fixed[0]]=1.
        with self.assertRaises(ValueError):a.d.ports.Sticking(m.mechanical,np.asarray(s.drive.q),v,fixed=fixed)

    def test_guide_cannot_replace_drive_or_material_port(self):
        m,e,s,fixed,info=f.initial()
        for index in (6,m.mechanical.size-2,m.mechanical.size-1):
            with self.assertRaises(ValueError):a.d.ports.Sticking(m.mechanical,np.asarray(s.drive.q),np.asarray(s.drive.v),fixed=(index,))

    def test_fixed_coordinates_and_energy_preserved_by_explicit_step(self):
        m,e,s,fixed,info=f.initial();end=a.h.step(m,s,1e-5,environment=e,fixed=fixed,clutch_capacity=120.,brake_capacity=145.,request=-1000.)
        np.testing.assert_array_equal(np.array(end.drive.q)[list(fixed)],np.array(s.drive.q)[list(fixed)])
        np.testing.assert_array_equal(np.array(end.drive.v)[list(fixed)],0.)
        self.assertLess(abs(a.energy(m,e,end)-a.energy(m,e,s)),1e-6)

    def test_radau_matches_small_step_reference_and_independent_heat(self):
        m,e,s,fixed,info=f.initial();explicit=s
        for _ in range(100):explicit=a.h.step(m,explicit,1e-5,environment=e,fixed=fixed,clutch_capacity=120.,brake_capacity=145.,request=-1000.)
        implicit,row=stiff.advance(m,e,s,.001,fixed=fixed,request=-1000.,tolerance=1e-9)
        for name in ('q','v','circuit'):np.testing.assert_allclose(getattr(implicit.drive,name),getattr(explicit.drive,name),atol=2e-6,rtol=0)
        self.assertIsNone(row['event']);self.assertLess(abs(row['energy_error_J']),1e-6);self.assertLess(row['heat_quadrature_correction_J'],1e-8)

    def test_stiff_interval_refinement_and_controller_callback(self):
        m,e,s,fixed,info=f.initial();a1,row=stiff.advance(m,e,s,.002,fixed=fixed,command=lambda s:-1000.,tolerance=1e-7)
        a2,row2=stiff.advance(m,e,s,.002,fixed=fixed,request=-1000.,tolerance=1e-9,maximum_step=.0005)
        for name in ('q','v','circuit'):np.testing.assert_allclose(getattr(a1.drive,name),getattr(a2.drive,name),atol=2e-6,rtol=0)


if __name__=='__main__':unittest.main()
