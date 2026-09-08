from dataclasses import replace
import math
import unittest
import numpy as np
from simulation.src.odm_sim import r11_spatial_cable as m
from simulation.src.odm_sim import r11_torsion as torsion


class SpatialTests(unittest.TestCase):
    def test_exact_planar_embedding(self):
        d2=m.base.Model(cells=8,gravity=(0.,0.),pinned=(True,True))
        d3=m.Model(cells=8,gravity=(0.,0.,0.),pinned=(True,True),bending_stiffness=0)
        p=tuple((1.03*i/8,.01*math.sin(math.pi*i/8)) for i in range(9))
        s2=m.base.State(0,1,p,((0.,0.),)*9)
        s3=m.State(0,1,tuple((*x,0.) for x in p),((0.,0.,0.),)*9,impulse=(0.,0.,0.))
        for _ in range(100):
            s2=m.base.step(d2,s2,.0001); s3=m.step(d3,s3,.0001)
        self.assertLess(max(abs(a-b) for p,q in zip(s2.positions,s3.positions) for a,b in zip(p,q)),1e-13)
        self.assertEqual(max(abs(p[2]) for p in s3.positions),0)

    def test_bending_force_is_energy_gradient_and_has_no_net_wrench(self):
        d=m.Model(cells=4,gravity=(0.,0.,0.))
        p=((0.,0.,0.),(.25,.01,0.),(.5,.02,.01),(.75,0.,.01),(1.,0.,0.))
        s=m.State(0,1,p,((0.,0.,0.),)*5,impulse=(0.,0.,0.)); row=d.additional_terms(s)
        self.assertLess(np.linalg.norm(np.sum(row['force'],axis=0)),1e-12)
        self.assertLess(np.linalg.norm(np.sum(np.cross(np.array(p),row['force']),axis=0)),1e-12)
        eps=1e-6
        for i in (1,2,3):
            for j in range(3):
                a=np.array(p); b=np.array(p); a[i,j]+=eps; b[i,j]-=eps
                derivative=(d.additional_terms(replace(s,positions=tuple(map(tuple,a))))['energy']-d.additional_terms(replace(s,positions=tuple(map(tuple,b))))['energy'])/(2*eps)
                self.assertAlmostEqual(derivative,-row['force'][i,j],places=8)

    def test_spatial_angular_momentum(self):
        d=m.Model(cells=8,gravity=(0.,0.,0.))
        p=tuple((1.02*i/8,.01*math.sin(i),.01*math.cos(i)) for i in range(9)); v=tuple((0.,.1*x[0],-.05*x[1]) for x in p)
        s=m.State(0,1,p,v,impulse=(0.,0.,0.)); initial=m.evaluate(d,s)
        for _ in range(100): s=m.step(d,s,.00002)
        row=m.evaluate(d,s)
        self.assertLess(np.linalg.norm(row['angular_momentum']-initial['angular_momentum']-s.angular_impulse),1e-10)
        self.assertLess(abs(row['energy']-initial['energy']+s.heat),1e-7)

    def test_guide_normal_gradient_and_sliding_loss(self):
        guide=m.Guide(friction=0,damping=0)
        d=m.Model(cells=2,bending_stiffness=0,guides=(guide,),gravity=(0.,0.,0.))
        s=m.State(0,.02,((.051,-.01,0.),(.051,0.,0.),(.051,.01,0.)),((0.,.1,0.),)*3,impulse=(0.,0.,0.))
        row=d.additional_terms(s)
        self.assertGreater(np.sum(row['external_force'],axis=0)[0],0)
        a=np.array(s.positions); b=a.copy(); a[1,0]+=1e-8; b[1,0]-=1e-8
        derivative=(d.additional_terms(replace(s,positions=tuple(map(tuple,a))))['energy']-d.additional_terms(replace(s,positions=tuple(map(tuple,b))))['energy'])/2e-8
        self.assertAlmostEqual(derivative,-row['force'][1,0],places=7)
        sliding=replace(d,guides=(replace(guide,friction=.2),)).additional_terms(s)
        self.assertGreater(sliding['loss'],0)

    def test_between_node_self_crossing_detected(self):
        d=m.Model(cells=3)
        s=m.State(0,3,((0.,0.,0.),(1.,1.,0.),(0.,1.,0.),(1.,0.,0.)),((0.,0.,0.),)*4,impulse=(0.,0.,0.))
        with self.assertRaises(m.EnergyError): d.additional_terms(s)
        self.assertAlmostEqual(m.segment_distance((0,0,0),(1,0,0),(.5,-1,.1),(.5,1,.1)),.1)

    def test_torsion_work_energy_and_momentum(self):
        d=torsion.Model(); s=torsion.State((0.,)*9,(0.,)*9); torque=(.001,)+(0.,)*8
        for _ in range(200): s=torsion.step(d,s,.0001,torque)
        row=torsion.inventory(d,s)
        self.assertLess(abs(row['energy']+s.heat-s.work),1e-12)
        self.assertAlmostEqual(row['angular_momentum'],.001*.02,places=12)

    def test_moving_guide_exchanges_work(self):
        guide=m.Guide(velocity=(.01,0.,0.),friction=0,damping=0)
        d=m.Model(cells=2,bending_stiffness=0,guides=(guide,),gravity=(0.,0.,0.))
        s=m.State(0,.02,((.051,-.01,0.),(.051,0.,0.),(.051,.01,0.)),((0.,0.,0.),)*3,impulse=(0.,0.,0.))
        initial=m.evaluate(d,s)['energy']
        for _ in range(100): s=m.step(d,s,.000001)
        self.assertGreater(s.work,0)
        self.assertLess(abs(m.evaluate(d,s)['energy']-initial+s.heat-s.work),1e-10)

    def test_torsion_inertia_is_geometry_consistent(self):
        d=torsion.Model(); masses,_,_=d.operators()
        self.assertAlmostEqual(float(sum(masses)),d.density*d.length*d.radius**2/2)
        with self.assertRaises(m.EnergyError): torsion.Model(rotary_inertia_per_length=1.)

    def test_guide_rotation_covariance(self):
        guide=m.Guide(); d=m.Model(cells=2,bending_stiffness=0,guides=(guide,),gravity=(0.,0.,0.))
        p=((.051,-.01,0.),(.051,0.,0.),(.051,.01,0.)); v=((0.,.1,.02),)*3
        s=m.State(0,.02,p,v,impulse=(0.,0.,0.)); row=d.additional_terms(s)
        rotation=np.array(((0.,0.,1.),(1.,0.,0.),(0.,1.,0.)))
        rotated=replace(s,positions=tuple(map(tuple,np.array(p)@rotation.T)),velocities=tuple(map(tuple,np.array(v)@rotation.T)))
        other=replace(d,guides=(replace(guide,axis=tuple(map(float,rotation@np.array(guide.axis)))),)).additional_terms(rotated)
        self.assertLess(np.linalg.norm(other['force']-row['force']@rotation.T),1e-12)
        self.assertAlmostEqual(row['energy'],other['energy']); self.assertAlmostEqual(row['loss'],other['loss'])


if __name__=='__main__': unittest.main()
