from dataclasses import replace
import unittest
import numpy as np
from simulation.src.odm_sim import r13_common_assembly as m
from simulation.src.odm_sim import r13_rotor_carrier as old
from simulation.tests.test_r13_storage_chain import fixture


class CommonAssemblyTests(unittest.TestCase):
    def test_unprojected_material_reconstruction(self):
        model,s=fixture((.1,-.2,-9.81)); world=m.world.from_chart(s)
        row=m.world.evaluate(model,world,check_contact=False)
        joined=m.material_with_rotors(model,world)
        np.testing.assert_allclose(row['acceleration'],joined['acceleration'],rtol=1e-10,atol=1e-10)
        self.assertLess(joined['force_residual'],1e-10); self.assertLess(joined['constraint_residual'],1e-10)

    def test_random_added_rotors_recover_independent_carrier_solver(self):
        rng=np.random.default_rng(131501)
        for _ in range(100):
            axes=rng.normal(size=(3,3)); axes/=np.linalg.norm(axes,axis=0)
            inertias=rng.uniform(.001,.03,3); speeds=rng.normal(size=3); torques=rng.normal(size=3)
            omega=rng.normal(size=3); base=np.diag(rng.uniform(1.,3.,3)); external=rng.normal(size=3)
            rotors=tuple(m.Rotor(float(j),tuple(map(float,a))) for j,a in zip(inertias,axes.T))
            added=m.add_rotors(base,external-np.cross(omega,base@omega),omega,(1.,0.,0.,0.),rotors,tuple(map(float,speeds)),tuple(map(float,torques)),0)
            a=np.linalg.solve(added['mass'],added['rhs'])
            reference=old.response(base+(axes*inertias)@axes.T,omega,axes,inertias,speeds,torques,external)
            np.testing.assert_allclose(a[:3],reference['alpha'],atol=2e-13)
            np.testing.assert_allclose(a[3:],reference['spin_acceleration'],atol=2e-11)
            self.assertAlmostEqual(.5*omega@base@omega+added['energy'],reference['energy'],places=12)

    def test_extra_support_changes_material_pressure_response(self):
        model,s=fixture(); state=m.world.from_chart(s); base=m.material_with_rotors(model,state)
        c=np.zeros((3,len(s.v))); c[:,3:6]=np.eye(3)
        held=m.material_with_rotors(model,state,extra_constraint=c,extra_target=np.zeros(3))
        self.assertLess(np.linalg.norm(held['acceleration'][3:6]),1e-11)
        self.assertGreater(np.linalg.norm(base['acceleration']-held['acceleration']),1e-4)
        # Pressure is recomputed from the COMMON acceleration, not old free-body acceleration.
        from simulation.src.odm_sim import r13_sliding_traction as sliding
        ports=sliding.ports(model,s)
        before=np.array([p['normal_constant']+p['normal_acceleration']@base['acceleration'] for p in ports])
        after=np.array([p['normal_constant']+p['normal_acceleration']@held['acceleration'] for p in ports])
        self.assertGreater(np.linalg.norm(after-before),1e-7)
        self.assertLess(held['force_residual'],1e-10)

    def test_ball_joint_recovers_old_articulated_body_kernel(self):
        from pathlib import Path
        b=m.world.body
        s=b.load_stage08a_scenario(Path(__file__).resolve().parents[1]/'scenarios/stage_08a_multibody_3d.json')
        rng=np.random.default_rng(131502)
        for _ in range(12):
            y=list(b.initial_state(s,s.cases[0])); y[7:13]=map(float,rng.normal(size=6)*.2); y[20:26]=map(float,rng.normal(size=6)*.2)
            kin=b._kinematics(s,tuple(y)); mass=np.zeros((12,12)); rhs=np.zeros(12); v=np.r_[y[7:13],y[20:26]]
            _,_,torque,_=b._joint_rotation(s,kin['ql'],kin['qu'],kin['wl'],kin['wu'])
            for k,suffix,mass_value,inertia,sign in ((0,'l',s.lower_mass_kg,s.lower_inertia_local_kg_m2,-1),(6,'u',s.upper_mass_kg,s.upper_inertia_local_kg_m2,1)):
                tensor=np.asarray(b.diagonal_world(kin['q'+suffix],inertia)); omega=np.array(kin['w'+suffix])
                mass[k:k+3,k:k+3]=mass_value*np.eye(3); mass[k+3:k+6,k+3:k+6]=tensor
                rhs[k:k+3]=(0.,-mass_value*s.gravity_m_per_s2,0.)
                rhs[k+3:k+6]=sign*np.array(torque)-np.cross(omega,tensor@omega)
            c,t=m.ball_joint(12,0,3,6,9,kin['rlj'],kin['ruj'],kin['wl'],kin['wu'],np.array(kin['pjl'])-kin['pju'],np.array(kin['vjl'])-kin['vju'],s.baumgarte_frequency_rad_per_s,s.baumgarte_damping_ratio)
            result=m.solve(mass,rhs,c,t,v); reference=b.body_derivative(s,tuple(y),air_drag_enabled=False)
            np.testing.assert_allclose(result['acceleration'],np.r_[reference.derivative[7:13],reference.derivative[20:26]],atol=1e-10)
            np.testing.assert_allclose(result['reactions'],reference.joint_force_on_lower_n,atol=1e-9)

    def test_bad_inertia_dependent_constraints_and_bad_axes_rejected(self):
        with self.assertRaises(m.EnergyError): m.solve(-np.eye(3),np.zeros(3),np.zeros((0,3)),np.zeros(0),np.zeros(3))
        with self.assertRaises(m.EnergyError): m.solve(np.eye(3),np.zeros(3),np.ones((2,3)),np.zeros(2),np.zeros(3))
        with self.assertRaises(m.EnergyError): m.Rotor(.1,(1.,1.,0.))

    def test_assembled_traction_recovers_standalone_and_power_with_support(self):
        from simulation.src.odm_sim import r13_coulomb_traction as contact
        model,s=fixture(); v=np.zeros(len(s.v)); v[14]=2.
        s=m.world.chain.consistent_state(model,s.q,v); state=m.world.from_chart(s); configuration=contact.Contact()
        reference=contact.evaluate(model,s,configuration)
        a=m.traction_response(model,state,configuration)
        np.testing.assert_allclose(a['acceleration'],reference['acceleration'],atol=1e-10,rtol=1e-10)
        self.assertEqual(a['modes'],reference['modes'])
        rotors=(m.Rotor(.002,(1.,0.,0.)),m.Rotor(.003))
        c=np.zeros((3,len(s.v)+2)); c[:,3:6]=np.eye(3)
        b=m.traction_response(model,state,configuration,rotors,(3.,-2.),(.02,-.03),extra_constraint=c,extra_target=np.zeros(3))
        self.assertLess(np.linalg.norm(b['acceleration'][3:6]),1e-10)
        self.assertLess(abs(b['energy_rate']-b['external_power']-b['constraint_power']+b['friction_power_loss']),1e-10)
        self.assertLess(b['force_residual'],1e-10)


if __name__=='__main__': unittest.main()
