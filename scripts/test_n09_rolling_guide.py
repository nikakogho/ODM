import copy,unittest
from dataclasses import asdict,replace
import numpy as np
from experiments import variational_winding as w,variational_compiled as compiled
from scripts import n09_rolling_guide as rolling,n04_model as a


def fixture():
    g=rolling.Guide((0.,0.,0.));radius=g.groove_major_radius-g.groove_minor_radius+.0025-.0002
    angles=np.linspace(-.7,.7,5);points=radius*np.column_stack((np.cos(angles),np.sin(angles),np.zeros(5)))
    m=w.Model(cells=4,total_length=1.,outlet=tuple(points[0]),guide_axial_inertia=.00002)
    q,v=w.initial(m,radius*1.4/1.001);q[7:19]=points[1:].ravel()
    return m,g,q,v


def config():
    c=a.reference();row=copy.deepcopy(c['package']['components'][-1])
    row.update(name='left_guide_block',group='guide',mass_kg=.292,center_m=[-.15,.1,.14],dimensions_m=[.09,.09,.03],source='Provisional guide inventory test, not selected hardware')
    c['package']['components'].append(row)
    c['guide_rotor']=dict(component_name=row['name'],axis_assembly=[0.,0.,1.],inertia_kg_m2=.00002)
    g=asdict(rolling.Guide((0.,0.,0.)));g.pop('center');g.update(center_assembly_m=row['center_m'],quadrature_order=16)
    c['rolling_guide']=g
    return c


class Tests(unittest.TestCase):
    def test_open_groove_has_no_spurious_midplane_rim_contact(self):
        g=rolling.Guide((0.,0.,0.));axis=np.array([0.,0.,1.]);rope_R=.0025
        bottom=g.groove_major_radius-g.groove_minor_radius
        for rho in np.linspace(bottom,2*g.outer_radius,201):
            depth,_,_=rolling.surface(np.array([rho,0.,0.]),axis,g,rope_R)
            self.assertAlmostEqual(max(depth,0.),max(bottom+rope_R-rho,0.),places=12)
        with self.assertRaises(ValueError):replace(g,outer_radius=g.groove_major_radius+g.groove_minor_radius)

    def test_compiled_port_matches_reference_across_pose_and_payout(self):
        m,g,q,v=fixture()
        for rate in (-.4,0.,.4):
            v[:]=np.random.default_rng(34).normal(0,.02,m.size);v[6]=rate;v[m.guide_index]=12.
            q[3:6]=(.001,-.002,.003)
            actual=rolling.evaluate(m,q,v,g,16);reference=rolling.evaluate_reference(m,q,v,g,16)
            np.testing.assert_allclose(actual[0],reference[0],rtol=1e-12,atol=1e-9)
            np.testing.assert_allclose(actual[1:3],reference[1:3],rtol=1e-12,atol=1e-10)
            for key in actual[3]:np.testing.assert_allclose(actual[3][key],reference[3][key],rtol=1e-12,atol=1e-9)

    def test_mass_kinetic_compiled_reference_and_internal_recoil(self):
        m,g,q,v=fixture();v[:]=np.random.default_rng(13).normal(0,.05,m.size);v[m.guide_index]=20.
        dense=w.mass(m,q);fast=compiled.mass(compiled.parameters(m),q)
        np.testing.assert_allclose(dense,fast,rtol=1e-12,atol=1e-12)
        self.assertAlmostEqual(.5*v@dense@v,w.kinetic(m,q,v),places=11)
        f=np.zeros(m.size);f[m.guide_index]=.1
        ref=w.evaluate(m,q,v,f);acc,_=compiled.evaluate_raw(compiled.parameters(m),q,v,f)
        np.testing.assert_allclose(acc,ref['acceleration'],rtol=1e-8,atol=2e-8)
        self.assertAlmostEqual(ref['energy_rate'],f@v,delta=1e-8)
        # At rest, an internal bearing torque cannot create total angular momentum.
        v[:]=0.;acc=w.evaluate(m,q,v,f)['acceleration'];canonical=dense@acc
        angular=canonical[3:6].copy()
        for i in range(m.cells):
            k=7+3*i;angular+=np.cross(q[k:k+3],canonical[k:k+3])
        np.testing.assert_allclose(angular,0.,atol=1e-9)
        self.assertLess(acc[5],0.);self.assertGreater(acc[m.guide_index],0.)

    def test_groove_conservative_force_matches_full_pose_derivative(self):
        m,g,q,v=fixture();q[9]+=.0003
        f,H,U,info=rolling.evaluate(m,q,v,g,16);self.assertGreater(info['active_samples'],0);self.assertGreater(U,0.)
        self.assertEqual(H,0.)
        def energy(x):return rolling.evaluate(m,x,np.zeros(m.size),g,16)[2]
        for j in (*range(7),*range(7,19),m.guide_index):
            h=1e-7;d=np.eye(m.size)[j]*h
            du=(energy(q-2*d)-8*energy(q-d)+8*energy(q+d)-energy(q+2*d))/(12*h)
            self.assertAlmostEqual(f[j],-du,delta=2e-5)
        self.assertAlmostEqual(f[m.guide_index],0.,places=10)

    def test_slip_passivity_both_directions_and_spin_response(self):
        m,g,q,v=fixture();elastic=rolling.evaluate(m,q,v,g,16)[0]
        for speed in (-30.,30.):
            v[:]=0.;v[m.guide_index]=speed;f,H,U,info=rolling.evaluate(m,q,v,g,16)
            self.assertGreater(H,0.);self.assertLess(f[m.guide_index]*speed,0.)
            self.assertAlmostEqual((f-elastic)@v+H,0.,delta=1e-10)
            self.assertGreater(info['bearing_heat_W'],0.)
            self.assertAlmostEqual(f[m.guide_index],info['contact_spin_torque_Nm']-info['bearing_torque_Nm'],places=10)

    def test_corigid_motion_has_no_slip_heat(self):
        m,g,q,v=fixture();omega=np.array([.1,.2,.3]);v[3:6]=omega;v[:3]=(.3,-.2,.1)
        for i in range(m.cells):v[7+3*i:10+3*i]=v[:3]+np.cross(omega,q[7+3*i:10+3*i])
        _,H,_,info=rolling.evaluate(m,q,v,g,16)
        self.assertGreater(info['active_samples'],0);self.assertLess(H,1e-20)

    def test_nonsmooth_seams_and_missing_rotor_reject(self):
        m,g,q,v=fixture()
        with self.assertRaises(ValueError):rolling.evaluate(replace(m,guide_axial_inertia=0.),q,v,g)
        # Exact sharp boundary is ambiguous; the exterior offset corner is resolved.
        with self.assertRaisesRegex(ValueError,'corner'):rolling.surface(np.array([g.outer_radius,0,g.half_width]),np.array([0.,0.,1.]),g,.0025)
        delta=np.array([g.outer_radius,0,g.half_width])+np.array([.001,0,.001])/np.sqrt(2)
        depth,normal,_=rolling.surface(delta,np.array([0.,0.,1.]),g,.0025)
        self.assertAlmostEqual(depth,.0015,places=12);np.testing.assert_allclose(normal,np.array([1.,0.,1.])/np.sqrt(2),atol=1e-12)
        depth,_,_=rolling.surface(np.array([0.,0.,1.]),np.array([0.,0.,1.]),g,.0025)
        self.assertLess(depth,0.)

    def test_inventory_spin_split_and_restart_preserve_actual_guide(self):
        c=config();m,e,s,report=a.build(c);mm=m.mechanical
        self.assertAlmostEqual(report['total_mass_kg'],165.85401240400544+.292)
        P=np.asarray(report['carrier_principal_to_assembly']);axis=np.array(c['guide_rotor']['axis_assembly'])
        reconstructed=P@np.diag(mm.dry_inertia)@P.T+sum(report['explicit_axial_moments'].values())*np.outer([0,1,0],[0,1,0])+mm.guide_axial_inertia*np.outer(axis,axis)
        np.testing.assert_allclose(reconstructed,report['carrier_rigid_tensor_before_axial_split'],atol=1e-12,rtol=1e-12)
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=True)]
        packet=a.pack(c,m,e,s,schedule,m.electrical.transfer.dt,a.energy(m,e,s));restored=a.unpack(a.restart.canonical(packet))
        self.assertEqual(restored[2],e);self.assertEqual(restored[3],s)
        with self.assertRaises(ValueError):a.pack(c,m,replace(e,guide=replace(e.guide,friction=.3)),s,schedule,m.electrical.transfer.dt,0.)
        bad=copy.deepcopy(c);bad['guide_rotor']['component_name']='nonexistent'
        with self.assertRaises(ValueError):a.build(bad)
        bad=copy.deepcopy(c);bad['guide_rotor']['inertia_kg_m2']=1.
        with self.assertRaises(ValueError):a.build(bad)


if __name__=='__main__':unittest.main()
