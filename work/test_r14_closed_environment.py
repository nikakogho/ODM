from dataclasses import replace
import unittest
import numpy as np
from . import r14_closed_environment as world
from simulation.src.odm_sim.r30_winding_inputs import reference


class EnvironmentTests(unittest.TestCase):
    def model(self):
        j=world.drive
        return j.Model(j.mechanical.Model(cells=4),j.electrical.from_inputs(reference()),'compiled')

    def test_stage_force_potential_gradient_and_dissipation(self):
        m=self.model();e=world.Environment();s=world.initial(e,m);y=np.asarray(s.drive.mechanical)
        y[:3]=(.02,.01,-.01);y[3:6]=(.3,-.1,.2);y[-5:-2]=(.1,.2,.3)
        for captured in (False,True):
            fh,fb,q,u=world.evaluate(e,m,y,captured)
            for index,force in ((0,fb[0]+e.support_damping*y[3]),(8+3*(m.mechanical.cells-1),fh[0]+(e.receiver_damping*y[-5] if captured else 0.))):
                a=y.copy();b=y.copy();a[index]+=1e-6;b[index]-=1e-6
                grad=(world.evaluate(e,m,a,captured)[3]-world.evaluate(e,m,b,captured)[3])/2e-6
                self.assertAlmostEqual(grad,-force,places=5)
            self.assertGreaterEqual(q,0.)

    def test_spring_launch_world_energy_and_reaction(self):
        m=self.model();e=world.Environment();s=world.initial(e,m);energy=world.accounted(e,m,s)
        for _ in range(200):s=world.step(e,m,s,1e-5,isolated=True)
        self.assertLess(s.drive.mechanical[0],0.)
        self.assertGreater(world.endpoints(m,np.asarray(s.drive.mechanical))[0][0],e.initial_span)
        self.assertLess(abs(world.accounted(e,m,s)-energy),1e-4)

    def test_capture_preserves_state_and_is_restart_exact(self):
        m=self.model();e=world.Environment(receiver_x=.6);s=world.initial(e,m)
        y=np.asarray(s.drive.mechanical);n=m.mechanical.cells
        y[6]=.59999;y[8:8+3*n]=np.linspace(0.,.59999,n+1)[1:,None].repeat(3,axis=1).ravel()
        y[8:8+3*n].reshape(-1,3)[:,1:]=0.
        y[8+3*n:8+6*n].reshape(-1,3)[:,0]=1.
        s=replace(s,drive=replace(s.drive,mechanical=tuple(map(float,y))))
        before=world.accounted(e,m,s);end=world.step(e,m,s,2e-5,isolated=True)
        self.assertTrue(end.captured);self.assertGreater(end.capture_time,0.);self.assertLess(end.capture_time,2e-5)
        self.assertLess(abs(world.accounted(e,m,end)-before),1e-6)
        self.assertEqual(world.step(e,m,end,1e-5),world.step(e,m,replace(end),1e-5))

    def test_environment_callback_rejects_invalid_heat(self):
        m=self.model();s=world.drive.initial(m)
        with self.assertRaises(ValueError):world.drive.step(m,s,1e-5,environment=lambda t,y:((0.,0.,0.),(0.,0.,0.),-1.))

    def test_aperture_miss_does_not_reset_flight(self):
        m=self.model();e=world.Environment(receiver_x=.6);s=world.initial(e,m);y=np.asarray(s.drive.mechanical);n=m.mechanical.cells
        y[6]=.59999;y[8:8+3*n].reshape(n,3)[:,0]=np.linspace(0.,.59999,n+1)[1:]
        y[8:8+3*n].reshape(n,3)[:,1]=.1
        y[8+3*n:8+6*n].reshape(n,3)[:,0]=1.
        s=replace(s,drive=replace(s.drive,mechanical=tuple(map(float,y))))
        end=world.step(e,m,s,2e-5,isolated=True)
        self.assertTrue(end.missed);self.assertFalse(end.captured);self.assertIsNone(end.capture_point)
        later=world.step(e,m,end,1e-5,isolated=True);self.assertTrue(later.missed)
