import copy,unittest
from dataclasses import replace
import numpy as np
from experiments import variational_winding as w,variational_compiled as compiled
from scripts import n09_swivel_body as swivel,n09_rolling_guide as rolling,n04_model as a,n09_held_response as held
from experiments import variational_ports as ports,variational_environment as env
from scripts import n09_free_pose_cable_tangent as pose,n09_held_tangent as tangent
from scripts.test_n09_rolling_guide import fixture as old_fixture,config as old_config


def fixture():
    old,g,qo,vo=old_fixture()
    m=replace(old,swivel_mass=.292,swivel_center=(0.,0.,0.),swivel_pivot=(0.,-.029,0.),swivel_axis=(1.,0.,0.),swivel_inertia=(.0003,0.,0.,0.,.0004,0.,0.,0.,.00035))
    q=np.insert(qo,m.swivel_index,0.);v=np.insert(vo,m.swivel_index,0.)
    return m,g,q,v


class SwivelBody(unittest.TestCase):
    def test_zero_yaw_locked_limit_exactly_recovers_existing_mass(self):
        old,g,qo,vo=old_fixture();m,g,q,v=fixture();keep=[i for i in range(m.size) if i!=m.swivel_index]
        np.testing.assert_allclose(w.mass(m,q)[np.ix_(keep,keep)],w.mass(old,qo),atol=1e-12,rtol=1e-12)
        self.assertAlmostEqual(w.potential(m,q),w.potential(old,qo),places=12)

    def test_direct_rigid_body_energy_replaces_reference_once(self):
        m,g,q,v=fixture();rng=np.random.default_rng(990)
        for angle in (-.8,0.,.6):
            q[m.swivel_index]=angle;q[3:6]=(.1,-.2,.05);v[:]=rng.normal(0,.1,m.size)
            self.assertAlmostEqual(swivel.delta_kinetic(m,q,v),.5*v@swivel.delta_mass(m,q)@v,delta=2e-14)
            M=w.mass(m,q);self.assertGreater(min(np.linalg.eigvalsh(M)),0.)
            self.assertAlmostEqual(w.kinetic(m,q,v),.5*v@M@v,delta=2e-12)
        v[:]=0.;v[m.swivel_index]=1.;q[m.swivel_index]=0.;q[3:6]=0.
        expected=m.swivel_inertia[0]+m.swivel_mass*.029**2
        self.assertAlmostEqual(w.mass(m,q)[m.swivel_index,m.swivel_index],expected,places=14)

    def test_point_velocity_matches_independent_position_difference(self):
        m,g,q,v=fixture();q[3:6]=(.2,.1,-.1);q[m.swivel_index]=.4;v=np.random.default_rng(42).normal(0,.1,m.size)
        m=replace(m,carriage_mass=.5,carriage_slope=(0.,.01,0.),carriage_center=m.swivel_center)
        def point(x):return x[:3]+w.rotation(x[3:6])[0]@swivel.local_point(m,x,m.swivel_center)[0]
        dt=1e-6;numerical=(point(q+dt*v)-point(q-dt*v))/(2*dt)
        R,J=w.rotation(q[3:6]);local,yaw=swivel.local_point(m,q,m.swivel_center)
        actual=v[:3]+np.cross(J@v[3:6],R@local)+R@np.asarray(m.carriage_slope)*v[6]+R@yaw*v[m.swivel_index]
        np.testing.assert_allclose(actual,numerical,atol=1e-11,rtol=1e-9)

    def test_compiled_mass_rhs_and_energy_include_yaw_derivatives(self):
        m,g,q,v=fixture();m=replace(m,gravity=(.2,-9.81,.3));q[m.swivel_index]=.3;q[3:6]=(.03,-.01,.02)
        v[:]=np.random.default_rng(110).normal(0,.02,m.size);f=np.zeros(m.size);f[m.swivel_index]=.1
        reference=w.evaluate(m,q,v,f);actual,M=compiled.evaluate_raw(compiled.parameters(m),q,v,f)
        np.testing.assert_allclose(M,reference['mass'],atol=1e-12,rtol=1e-12)
        np.testing.assert_allclose(actual,reference['acceleration'],atol=2e-8,rtol=1e-8)
        self.assertAlmostEqual(reference['energy_rate'],f@v,delta=1e-8)

    def test_guide_contact_yaw_force_matches_potential_gradient(self):
        m,g,q,v=fixture();q[m.swivel_index]=.005
        force,H,U,info=rolling.evaluate(m,q,v,g)
        self.assertGreater(info['active_samples'],0)
        for index in (0,1,2,3,4,5,6,m.swivel_index,9,12):
            step=1e-7;d=np.eye(m.size)[index]*step
            energy=lambda x:rolling.evaluate(m,x,np.zeros(m.size),g)[2]
            derivative=(energy(q-2*d)-8*energy(q-d)+8*energy(q+d)-energy(q+2*d))/(12*step)
            self.assertAlmostEqual(force[index],-derivative,delta=3e-5)
        self.assertEqual(H,0.)

    def test_compiled_contact_and_slip_power_match_full_mapping(self):
        m,g,q,v=fixture();g=replace(g,swivel_viscous=.01,swivel_coulomb=.002)
        q[m.swivel_index]=.005;q[3:6]=(.001,-.002,.003)
        for speed in (-2.,2.):
            v[:]=np.random.default_rng(111).normal(0,.01,m.size);v[m.swivel_index]=speed;v[m.guide_index]=4.
            actual=rolling.evaluate(m,q,v,g);reference=rolling.evaluate_reference(m,q,v,g)
            np.testing.assert_allclose(actual[0],reference[0],atol=1e-8,rtol=1e-11)
            np.testing.assert_allclose(actual[1:3],reference[1:3],atol=1e-10,rtol=1e-11)
            elastic=rolling.evaluate(m,q,np.zeros(m.size),g)[0]
            self.assertGreater(actual[1],0.);self.assertGreater(actual[3]['swivel_bearing_heat_W'],0.)
            self.assertAlmostEqual((actual[0]-elastic)@v+actual[1],0.,delta=1e-9)

    def test_config_inventory_roundtrip_and_explicit_friction(self):
        c=old_config();base=a.build(c);name=c['guide_rotor']['component_name']
        c['swivel']=dict(components=[name],pivot_assembly_m=[-.15,.07,.14],axis_assembly=[1.,0.,0.],initial_yaw_rad=.1)
        c['rolling_guide'].update(swivel_viscous=.01,swivel_coulomb=.001,swivel_speed_regularization=.01)
        m,e,s,report=a.build(c)
        self.assertAlmostEqual(base[3]['total_mass_kg'],report['total_mass_kg'])
        self.assertEqual(m.mechanical.swivel_mass,.292);self.assertEqual(s.drive.q[m.mechanical.swivel_index],.1)
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=True)]
        packet=a.pack(c,m,e,s,schedule,m.electrical.transfer.dt,a.energy(m,e,s));restored=a.unpack(a.restart.canonical(packet))
        self.assertEqual(restored[1],m);self.assertEqual(restored[2],e);self.assertEqual(restored[3],s)
        bad=copy.deepcopy(c);del bad['rolling_guide']['swivel_coulomb']
        with self.assertRaises(ValueError):a.build(bad)
        bad=copy.deepcopy(c);bad['swivel']['components']=[name,name]
        with self.assertRaises(ValueError):a.build(bad)

    def test_legacy_guide_input_has_explicit_zero_yaw_upgrade(self):
        c=old_config()
        for name in ('swivel_viscous','swivel_coulomb','swivel_speed_regularization'):c['rolling_guide'].pop(name)
        m,e,_,_=a.build(c);self.assertEqual(m.mechanical.swivel_mass,0.);self.assertEqual(e.guide.swivel_coulomb,0.)

    def test_invalid_owner_axis_tensor_rejected(self):
        m,g,q,v=fixture()
        for change in (dict(swivel_axis=(0.,0.,1.)),dict(swivel_mass=m.dry_mass),dict(swivel_mass=0.),dict(swivel_inertia=(0.,)*9)):
            with self.assertRaises(ValueError):replace(m,**change)

    def test_uniform_translation_keeps_total_mass_at_any_yaw(self):
        m,g,q,v=fixture();m=replace(m,person_mass=120.)
        q,v=w.initial(m,.04);q[m.swivel_index]=.8;velocity=np.array([.1,.2,-.3]);v[:3]=velocity
        for i in range(m.cells):v[7+3*i:10+3*i]=velocity
        v[m.size-8:m.size-5]=velocity
        total=m.dry_mass+m.person_mass+m.hook_mass+m.density*m.total_length
        self.assertAlmostEqual(2*w.kinetic(m,q,v),total*(velocity@velocity),places=11)

    def test_internal_yaw_torque_preserves_total_angular_momentum(self):
        m,g,q,v=fixture();q[m.swivel_index]=.7;force=np.zeros(m.size);force[m.swivel_index]=.1
        answer=w.evaluate(m,q,v,force);canonical=answer['mass']@answer['acceleration'];angular=canonical[3:6].copy()
        for i in range(m.cells):
            k=7+3*i;angular+=np.cross(q[k:k+3],canonical[k:k+3])
        np.testing.assert_allclose(angular,0.,atol=1e-9)
        self.assertGreater(answer['acceleration'][m.swivel_index],0.)
        self.assertLess(answer['acceleration'][3],0.)

    def test_fixed_mass_shortcuts_reject_yaw_and_missing_owner_rejects_friction(self):
        m,g,q,v=fixture();m=replace(m,person_mass=120.);q,v=w.initial(m,.04)
        system=ports.Sticking(m,q,v,brake=True,clutch=False,fixed=(3,4,5,m.size-5,m.size-4,m.size-3))
        self.assertFalse(held.applicable(system))
        dm=a.d.Model(m,a.d.electrical.from_inputs(a.old_electrical()));state=a.d.initial(dm,length=.04,mode='both')
        environment=rolling.Environment(env.Environment(m),g)
        self.assertFalse(tangent.applicable(dm,environment,state,system.fixed))
        self.assertFalse(pose.applicable(dm,environment,state,()))
        old,og,oq,ov=old_fixture()
        with self.assertRaises(ValueError):rolling.evaluate(old,oq,ov,replace(og,swivel_viscous=.01))


if __name__=='__main__':unittest.main()
