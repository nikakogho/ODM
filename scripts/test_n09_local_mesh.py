"""Nonuniform moving-material joins, not route/mission qualification."""
import unittest
from dataclasses import replace,asdict
import numpy as np
from experiments import variational_winding as w,variational_compiled as compiled
from scripts import n09_mesh_contract as mesh,variational_dissipation as diss
from scripts import n09_moving_guide as guide,cable_bending as bending
from scripts import n04_model as a


def model(cells=4):
    p=mesh.outlet_refined(2,cells-2,.15,.3,19.9)
    return w.Model(cells=cells,total_length=20.,ea=250000.,gravity=(.2,-9.81,.3),
        mesh_offsets=p.offsets_m,mesh_fractions=p.length_fractions,
        mesh_domain=(p.minimum_length_m,p.maximum_length_m))


class Tests(unittest.TestCase):
    def test_uniform_explicit_partition_reproduces_default(self):
        m=w.Model(cells=4);p=mesh.uniform(4,.1,24.9)
        n=replace(m,mesh_offsets=p.offsets_m,mesh_fractions=p.length_fractions,mesh_domain=(.1,24.9))
        q,v=w.initial(m,8.,1.002);q[3:6]=(.1,.2,-.1);v[:]=np.random.default_rng(51).normal(0,.1,m.size)
        np.testing.assert_allclose(w.mass(m,q),w.mass(n,q),rtol=1e-14,atol=1e-14)
        self.assertAlmostEqual(w.kinetic(m,q,v),w.kinetic(n,q,v),places=12)
        self.assertAlmostEqual(w.potential(m,q),w.potential(n,q),places=12)

    def test_dense_sparse_kinetic_and_full_acceleration(self):
        m=model();q,v=w.initial(m,8.,1.003);q[3:6]=(.12,-.04,.06)
        # Rotation changes the outlet; preserve a regular near-straight first cell.
        origin=w.kinematics(m,q)[3][0]
        for i,knot in enumerate(w.reference_knots(m,q[6])[1:]):q[7+3*i:10+3*i]=origin+np.array([knot*1.003,.001*np.sin(knot),.002*np.sin(knot)])
        v[:]=np.random.default_rng(61).normal(0,.02,m.size);v[6]=-.3
        dense=w.mass(m,q);sparse=compiled.mass(compiled.parameters(m),q)
        np.testing.assert_allclose(sparse,dense,rtol=1e-12,atol=1e-12)
        self.assertGreater(np.linalg.eigvalsh(dense)[0],0.)
        self.assertAlmostEqual(.5*v@dense@v,w.kinetic(m,q,v),places=11)
        for sign in (-1,1):
            v[6]=sign*.3;ref=w.evaluate(m,q,v);actual,_=compiled.evaluate_raw(compiled.parameters(m),q,v,np.zeros(m.size))
            np.testing.assert_allclose(actual,ref['acceleration'],rtol=3e-9,atol=2e-7)
            self.assertAlmostEqual(ref['energy_rate'],0.,delta=2e-9)

    def test_translation_mass_and_material_velocity(self):
        m=replace(model(),gravity=(0.,0.,0.));q,v=w.initial(m,8.,1.001)
        u=np.array([.3,-.2,.1]);v[:3]=u
        for i in range(m.cells):v[7+3*i:10+3*i]=u
        total=m.dry_mass+m.hook_mass+m.density*m.total_length
        self.assertAlmostEqual(w.kinetic(m,q,v),.5*total*(u@u),places=12)
        rate=-.4;v[:]=0.;v[6]=rate
        for i,b in enumerate(m.mesh_fractions[1:]):v[7+3*i]=b*rate*1.001
        points,maps=w.kinematics(m,q)[3:]
        for i in range(m.cells):
            h,hp,b=w.reference_element(m,q[6],i)
            for z in (.1,.7):
                material=((1-z)*maps[i]+z*maps[i+1])@v+(1-b-z*hp)*rate*(points[i+1]-points[i])/h
                np.testing.assert_allclose(material,[rate*1.001,0,0],atol=1e-14)

    def test_dissipation_compiled_reference_and_passivity(self):
        m=model();q,v=w.initial(m,8.,1.001);v[:]=np.random.default_rng(81).normal(0,.03,m.size)
        p=diss.Parameters(strain_viscosity=20.)
        for speed in (-.3,.3):
            v[6]=speed;f,air,heat=diss.evaluate(m,q,v,p);fr,ar,hr=diss.evaluate_reference(m,q,v,p)
            np.testing.assert_allclose(f,fr,rtol=1e-12,atol=1e-11)
            self.assertAlmostEqual(air,ar,places=12);self.assertAlmostEqual(heat,hr,places=10)
            self.assertGreaterEqual(air+heat,0.);self.assertAlmostEqual(f@v+air+heat,0.,delta=1e-9)

    def test_bending_and_moving_contact_potential_derivatives(self):
        m=model();q,v=w.initial(m,8.,1.001);q[8]+=.005;q[11]+=.01
        p=bending.Parameters(.1)
        g=(guide.Guide('upper',tuple(np.array(m.outlet)+[.11,.031,0]),.04,100000.,.2),
           guide.Guide('upper',tuple(np.array(m.outlet)+[2.,.3,0]),.6,100000.,.2))
        for fn in (lambda x:bending.evaluate(m,x,p),lambda x:(lambda row:(row[0],row[2]))(guide.evaluate(m,x,np.zeros(m.size),g,16))):
            f,U=fn(q);self.assertGreater(U,0.)
            for j in (*range(7),7,8,10,11):
                # A 0.1 micrometre two-point probe loses digits in the larger
                # contact energy. Fourth-order differences retain the same
                # force gate without requiring a cancellation-sized probe.
                step=2e-6;d=np.zeros(m.size);d[j]=step
                derivative=(fn(q-2*d)[1]-8*fn(q-d)[1]+8*fn(q+d)[1]-fn(q+2*d)[1])/(12*step)
                self.assertAlmostEqual(f[j],-derivative,delta=2e-6)
        v[:]=np.random.default_rng(71).normal(0,.1,m.size)
        f,H,U,info=guide.evaluate(m,q,v,g,16);elastic=guide.evaluate(m,q,np.zeros(m.size),g,16)[0]
        self.assertNotEqual(elastic[6],0.)
        self.assertGreater(H,0.);self.assertAlmostEqual((f-elastic)@v+H,0.,places=10)

    def test_free_tangent_local_length_and_clip(self):
        from scripts import n09_transport as transport,n09_free_tangent as tangent
        p=mesh.outlet_refined(2,2,.15,.3,19.9)
        _,m,e,s,fixed,_=transport.fixture('straight_payout',4,viscosity=20.,partition=p)
        q=np.array(s.drive.q);origin=w.kinematics(m.mechanical,q)[3][0]
        q[7:19]=(origin+(w.kinematics(m.mechanical,q)[3][1:]-origin)*1.001).ravel()
        active=[i for i in range(m.mechanical.size) if i not in fixed]
        for rate in (-.3,200.):
            v=np.array(s.drive.v);v[6]=rate;F,K,C=tangent.cable_port(m,e,q,v);step=1e-7
            for i in active:
                d=np.eye(len(q))[i]*step
                k=(tangent.cable_port(m,e,q+d,v,False)[0]-tangent.cable_port(m,e,q-d,v,False)[0])/(2*step)
                c=(tangent.cable_port(m,e,q,v+d,False)[0]-tangent.cable_port(m,e,q,v-d,False)[0])/(2*step)
                np.testing.assert_allclose(K[active,i],k[active],rtol=2e-6,atol=.005)
                np.testing.assert_allclose(C[active,i],c[active],rtol=2e-5,atol=2e-4)

    def test_local_explicit_and_self_contact_limits_fail_closed(self):
        from scripts import n09_transport as transport,cable_self_contact as contact
        p=mesh.outlet_refined(2,2,.15,.3,19.9)
        with self.assertRaisesRegex(ValueError,'stability envelope'):transport.run('straight_payout',4,duration=.001,maximum_step=.00001,integration_method='DOP853',partition=p)
        m=model();q,v=w.initial(m,8.)
        with self.assertRaisesRegex(ValueError,'Nonuniform self-contact'):contact.evaluate(m,q,contact.Parameters(enabled=True))

    def test_model_domain_and_input_roundtrip(self):
        m=model();q,v=w.initial(m,8.);q[6]=.2
        with self.assertRaises(ValueError):w.validate(m,q)
        with self.assertRaises(ValueError):replace(m,mesh_fractions=(0.,1.))
        c=a.reference();p=mesh.outlet_refined(2,2,.15,.3,19.9);c['cable'].update(cells=4,partition=asdict(p))
        runtime,env,state,report=a.build(c);self.assertEqual(runtime.mechanical.mesh_offsets,p.offsets_m)
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=True)]
        packed=a.pack(c,runtime,env,state,schedule,runtime.electrical.transfer.dt,a.energy(runtime,env,state))
        restored=a.unpack(a.restart.canonical(packed))
        self.assertEqual(restored[1],runtime);self.assertEqual(restored[3],state)
        # No hidden default 1 m initialization may reject a valid long-only mesh.
        c['cable']['partition']['minimum_length_m']=4.
        runtime,env,state,_=a.build(c)
        packed=a.pack(c,runtime,env,state,schedule,runtime.electrical.transfer.dt,a.energy(runtime,env,state))
        self.assertEqual(a.unpack(a.restart.canonical(packed))[3],state)


if __name__=='__main__':unittest.main()
