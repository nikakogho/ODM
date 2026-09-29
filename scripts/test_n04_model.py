import copy,json,unittest
from dataclasses import replace
import numpy as np
from scripts import n04_model as a


class Tests(unittest.TestCase):
    def test_mass_is_owned_once(self):
        m,e,s,r=a.build(a.reference());self.assertAlmostEqual(r['total_mass_kg'],165.85401240400544)
        self.assertEqual(m.mechanical.person_mass,122.)
        q=np.array(s.drive.q);v=np.zeros(m.mechanical.size);shift=np.array([.3,-.2,.1]);v[:3]=shift
        for i in range(m.mechanical.cells):v[7+3*i:10+3*i]=shift
        v[m.mechanical.size-8:m.mechanical.size-5]=shift
        self.assertAlmostEqual(2*a.w.kinetic(m.mechanical,q,v),r['total_mass_kg']*float(shift@shift),places=9)

    def test_axial_inertia_not_counted_twice(self):
        m,e,s,r=a.build(a.reference());P=np.asarray(r['carrier_principal_to_assembly'])
        reconstructed=P@np.diag(m.mechanical.dry_inertia)@P.T+sum(r['explicit_axial_moments'].values())*np.outer([0,1,0],[0,1,0])
        np.testing.assert_allclose(reconstructed,r['carrier_rigid_tensor_before_axial_split'],atol=1e-12,rtol=0)

    def test_outlet_and_straps_retain_world_geometry(self):
        c=a.reference();m,e,s,r=a.build(c);q=np.asarray(s.drive.q)
        p,_=a.e.point(m.mechanical,q,a.e.Point('upper',m.mechanical.outlet));np.testing.assert_allclose(p,c['outlet_assembly_m'],atol=1e-14)
        for spring,raw in zip(e.springs,c['straps']):
            p,_=a.e.point(m.mechanical,q,spring.a);np.testing.assert_allclose(p,raw['chassis_assembly_m'],atol=1e-14)
            p,_=a.e.point(m.mechanical,q,spring.b);np.testing.assert_allclose(p,np.array(c['person']['center_assembly_m'])+raw['person_local_m'],atol=1e-14)
            self.assertEqual(spring.rest,raw['rest_m'])

    def test_edit_geometry_and_person_rebuilds_not_relabels(self):
        c=a.reference();m,e,s,r=a.build(c);c['package']['drum']['barrel_wall_m']*=1.3;c['person']['mass_kg']=90.
        changed,_,_,new=a.build(c)
        self.assertEqual(changed.mechanical.person_mass,92.);self.assertNotEqual(changed.mechanical.drum_axial_inertia,m.mechanical.drum_axial_inertia)
        self.assertNotEqual(new['carrier_principal_to_assembly'],r['carrier_principal_to_assembly'])
        self.assertAlmostEqual(changed.mechanical.core_radius-m.mechanical.core_radius,.0009)

    def test_rope_centerline_is_outside_actual_barrel_wall(self):
        c=a.reference();m,_,_,r=a.build(c);g=c['package']['drum'];mm=m.mechanical
        expected=g['core_radius_m']+g['barrel_wall_m']+g['rope_diameter_m']/2
        self.assertAlmostEqual(mm.core_radius,expected,places=14)
        for L in (1e-6,8.,19.999999):
            self.assertGreaterEqual(a.d.ports.radius(mm,L)-mm.diameter/2,g['core_radius_m']+g['barrel_wall_m'])
        self.assertEqual(r['winding_geometry']['schema'],'rope-centreline-annulus-v2')
        # Independent layer count starts at barrel SURFACE plus half a rope,
        # not another half-diameter added to the continuum centreline radius.
        self.assertAlmostEqual(r['winding_reduction_comparison'][0]['layer_radius_m'],expected)

    def test_impossible_or_inconsistent_inputs_rejected(self):
        for change in ('length','rope_mass','rotor','direction','straps'):
            c=a.reference()
            if change=='length':c['cable']['initial_length_m']=30.
            elif change=='rope_mass':c['cable']['total_length_m']=19.
            elif change=='rotor':c['rotors']['motor_J_kg_m2']=1.
            elif change=='direction':c['cable']['direction']=[0,2,0]
            else:c['straps'][0]['rest_m']=-1.
            with self.assertRaises(ValueError,msg=change):a.build(c)

    def test_passive_strap_virtual_work_independent_difference(self):
        m,e,s,r=a.build(a.reference());q=np.asarray(s.drive.q);v=np.linspace(-.03,.04,m.mechanical.size)
        force,heat,U=e.evaluate(q,v);step=1e-6;rate=(e.potential(q+step*v)-e.potential(q-step*v))/(2*step)
        self.assertLess(abs(float(force@v)+rate+heat),2e-6)

    def test_reference_compiled_acceleration_parity(self):
        from experiments import variational_compiled as compiled
        m,e,s,r=a.build(a.reference());q=np.asarray(s.drive.q);v=np.asarray(s.drive.v);f=e(q,v)[0]
        reference=a.w.evaluate(m.mechanical,q,v,f)['acceleration'];fast=compiled.evaluate_raw(compiled.parameters(m.mechanical),q,v,f)[0]
        np.testing.assert_allclose(fast,reference,rtol=2e-10,atol=2e-9)

    def test_source_bound_restart_and_next_step(self):
        c=a.reference();m,e,s,r=a.build(c);commands=[dict(time=0.,request=-100.,clutch_capacity=100.,brake_capacity=0.,isolated=False)]
        args={k:v for k,v in commands[0].items() if k!='time'}
        s=a.h.step(m,s,1e-5,environment=e,**args);packet=a.pack(c,m,e,s,commands,1e-5,a.energy(m,e,s))
        restored=a.unpack(a.restart.canonical(packet));self.assertEqual(restored[3],s)
        self.assertEqual(a.h.step(m,s,1e-5,environment=e,**args),a.h.step(restored[1],restored[3],1e-5,environment=restored[2],**args))
        packet['payload']['sources']={};packet['sha256']=a.restart.digest(packet['payload'])
        with self.assertRaises(ValueError):a.unpack(json.dumps(packet))

    def test_source_bound_restart_rejects_changed_config(self):
        c=a.reference();m,e,s,r=a.build(c);commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=False)]
        packet=a.pack(c,m,e,s,commands,1e-5,a.energy(m,e,s));packet['payload']['config']['person']['mass_kg']=90.;packet['sha256']=a.restart.digest(packet['payload'])
        with self.assertRaises(ValueError):a.unpack(a.restart.canonical(packet))

    def test_unknown_input_or_phantom_transmission_rejected(self):
        c=a.reference();c['cable']['hidden_stiffness']=1.
        with self.assertRaises(ValueError):a.build(c)
        c=a.reference();c['package']['components'][0]['center_m'][0]+=.1
        with self.assertRaises(ValueError):a.build(c)
        c=a.reference();c['provenance']['status']='measured'
        with self.assertRaises(ValueError):a.build(c)


if __name__=='__main__':unittest.main()
