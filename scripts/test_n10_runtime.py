"""Small reference-system checks, not qualification of the N09 package."""
from dataclasses import replace,asdict
import json,unittest
import numpy as np
from experiments import variational_electrical as d,variational_winding as w,variational_hybrid as h,variational_environment as e
from scripts import n10_drive_loss as loss,variational_restart as restart,n04_model as adapter
from simulation.src.odm_sim.r30_winding_inputs import reference


class Tests(unittest.TestCase):
    def fixture(self):
        mm=w.Model(cells=1,ea=100.,traverse_rotor_inertia=.001,traverse_rotor_ratio=1.1)
        m=d.Model(mm,d.electrical.from_inputs(reference()),drive_loss=loss.Parameters())
        s=d.initial(m);q=np.array(s.q);v=np.zeros(mm.size)
        q[-1]=.01;v[6]=.01;v[-1]=2.;v[-2]=3.
        return m,replace(s,q=tuple(q),v=tuple(v),isolated=True)

    def test_material_virtual_power_both_signs(self):
        m,s=self.fixture()
        for sign in (-1.,1.):
            v=np.array(s.v)*sign;f,heat=d.loss_ports(m,np.array(s.q),v)
            self.assertAlmostEqual(float(f@v)+sum(heat),0.,places=12)
            self.assertTrue(all(x>=0 for x in heat))
            phase=m.mechanical.traverse_rotor_ratio/w.winding_radius(m.mechanical,s.q[6])
            r=loss.evaluate(m.drive_loss,0.,0.,float(phase*v[6]))
            self.assertAlmostEqual(f[6],r['traverse_torque_Nm']*phase)

    def test_force_is_shared_with_mode_selection(self):
        m,s=self.fixture();n=m.mechanical.size
        y,rhs,_=d.interval(m,s,isolated=True)
        np.testing.assert_allclose(rhs(y)[n:2*n],h.system(m,s)[3],rtol=1e-12,atol=1e-12)
        off=replace(m,drive_loss=None)
        mass=w.mass(m.mechanical,np.array(s.q))
        np.testing.assert_allclose(mass@(h.system(m,s)[3]-h.system(off,s)[3]),d.loss_ports(m,np.array(s.q),np.array(s.v))[0],atol=1e-9)

    def test_zero_law_exact_old_layout_and_force(self):
        m,s=self.fixture();old=replace(m,drive_loss=None);zero=replace(m,drive_loss=loss.Parameters(0.,0.,0.,0.))
        y0,f0,end0=d.interval(old,s);y1,f1,end1=d.interval(zero,s)
        self.assertEqual(len(y1),len(y0)+2)
        np.testing.assert_array_equal(f0(y0),f1(y1)[:-2])
        self.assertEqual(end0(y0,0),end1(y1,0))

    def test_state_heat_persists_once_and_bad_states_fail(self):
        m,s=self.fixture();hot=replace(s,drive_loss_heat=(3.,7.))
        self.assertAlmostEqual(d.accounted(m,hot)-d.accounted(m,s),10.,places=8)
        y,rhs,finish=d.interval(m,hot)
        self.assertEqual(finish(y,0),hot)
        np.testing.assert_array_equal(rhs(y)[-2:],d.loss_ports(m,np.array(s.q),np.array(s.v))[1])
        self.assertEqual(len(rhs.ledger_rates(y)),12)
        for bad in ((-1.,0.),(0.,),[0.,0.],(float('nan'),0.)):
            with self.assertRaises(ValueError):d.validate(m,replace(s,drive_loss_heat=bad))
        with self.assertRaises(ValueError):d.validate(replace(m,drive_loss=None),hot)

    def test_static_no_holding_credit(self):
        m,s=self.fixture();v=np.zeros(m.mechanical.size)
        f,heat=d.loss_ports(m,np.array(s.q),v)
        np.testing.assert_array_equal(f,0.);self.assertEqual(sum(heat),0.)

    def test_isolated_step_energy_and_heat(self):
        m,s=self.fixture();base=d.accounted(m,s)
        for _ in range(10):s=d.step(m,s,1e-6,isolated=True)
        self.assertLess(abs(d.accounted(m,s)-base),1e-7)
        self.assertTrue(all(x>0 for x in s.drive_loss_heat))

    def test_restart_exact_next_step(self):
        m,s=self.fixture();s=d.step(m,s,1e-6,isolated=True)
        env=e.Environment(m.mechanical,());hs=h.State(s)
        commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=True)]
        blob=restart.pack(m,env,hs,commands,dt=1e-6,energy_reference=d.accounted(m,s))
        mm,ee,ss,*_=restart.unpack(json.dumps(blob))
        self.assertEqual((mm,ee,ss),(m,env,hs))
        self.assertEqual(d.step(mm,ss.drive,1e-6),d.step(m,s,1e-6))
        del blob['payload']['model']['drive_loss']['gear_load_fraction']
        blob['sha256']=restart.digest(blob['payload'])
        with self.assertRaises(ValueError):restart.unpack(json.dumps(blob))

    def test_configuration_ownership(self):
        c=adapter.reference();c['drive_loss']=asdict(loss.Parameters(0.,0.,0.,0.))
        m,*_=adapter.build(c);self.assertIsNotNone(m.drive_loss)
        c['drive_loss']=asdict(loss.Parameters())
        with self.assertRaisesRegex(ValueError,'owned phased'):adapter.build(c)
        c['drive_loss']={'garbage':1}
        with self.assertRaises(ValueError):adapter.build(c)

    def test_stiff_interval_heat_and_refinement(self):
        from scripts import n05_stiff_interval as stiff
        m,s=self.fixture();env=e.Environment(m.mechanical,())
        fixed=tuple(i for i in range(m.mechanical.size) if i not in (6,m.mechanical.size-2,m.mechanical.size-1))
        ends=[]
        for tol in (1e-7,1e-8):
            end,row=stiff.advance(m,env,h.State(s),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=True,tolerance=tol,maximum_step=.0002)
            self.assertTrue(row['completed_interval'])
            self.assertLess(abs(row['energy_error_J']),1e-6)
            self.assertLess(row['heat_quadrature_correction_J'],10*tol)
            self.assertTrue(all(x>0 for x in end.drive.drive_loss_heat));ends.append(end.drive)
        np.testing.assert_allclose(ends[0].q,ends[1].q,atol=1e-8,rtol=0)
        np.testing.assert_allclose(ends[0].v,ends[1].v,atol=1e-6,rtol=0)
        np.testing.assert_allclose(ends[0].drive_loss_heat,ends[1].drive_loss_heat,atol=1e-8,rtol=0)

    def test_unqualified_specialized_solver_rejected(self):
        from scripts import n05_stiff_interval as stiff
        m,s=self.fixture();env=e.Environment(m.mechanical,())
        with self.assertRaisesRegex(ValueError,'full finite'):
            stiff.advance(m,env,h.State(s),.001,mechanical_jacobian='held')


if __name__=='__main__':unittest.main()
