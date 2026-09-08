import math
import unittest
from simulation.src.odm_sim import r02_finite_guide as m


def states(n=16,guide=None):
    guide=guide or m.Guide(); end_arc=.5+guide.length/1.03; end=end_arc+.5
    spans=[]
    for lo,hi,origin in ((0,.5,-.515),(.5,end_arc,0),(end_arc,end,0)):
        h=(hi-lo)/n
        spans.append(m.g.a.State(lo,hi,(1.03,)*n,tuple(.01*math.sin(math.pi*(lo+(i+.5)*h)/end) for i in range(n)),origin))
    return tuple(spans)


class FiniteGuideTests(unittest.TestCase):
    def test_uniform_force_quadrature_refines(self):
        guide=m.Guide(); material=m.g.a.Material(); errors=[]
        for n in (8,16,32,64):
            arc=m.g.a.State(0,guide.length/1.03,(1.03,)*n,(.2,)*n,0)
            row=m.contact(guide,material,arc); expected=3-material.rho*.2**2/1.03
            errors.append(max(abs(row['force_on_cable'][0]-expected),abs(row['force_on_cable'][1]-expected)))
            self.assertLess(abs(row['normal_work_rate']),1e-12)
            self.assertLess(m.g.p.norm(row['moment_about_world_origin']),1e-12)
        self.assertTrue(all(b<.26*a for a,b in zip(errors,errors[1:])))

    def test_circle_geometry_and_arc_mass(self):
        guide=m.Guide(); row=m.contact(guide,m.g.a.Material(),states()[1])
        for point in row['points']: self.assertAlmostEqual(m.g.p.norm(point),guide.radius)
        self.assertAlmostEqual(row['arc_mass'],.2*guide.length/1.03)
        self.assertGreater(row['arc_energy'],0)

    def test_three_spans_evolve_and_conserve(self):
        guide=m.Guide(); material=m.g.a.Material(); current=states(); initial=current
        energy=sum(s.inventory(material)['energy'] for s in current); work=loss=0
        for _ in range(200):
            current,row=m.advance(guide,material,current,.00005)
            work+=row['external_energy_input']; loss+=row['numerical_energy_defect']
        self.assertNotEqual(current[1].velocities,initial[1].velocities)
        self.assertAlmostEqual(sum(s.inventory(material)['mass'] for s in current),sum(s.inventory(material)['mass'] for s in initial))
        self.assertAlmostEqual(energy+work-loss,sum(s.inventory(material)['energy'] for s in current),places=12)
        self.assertLess(abs(current[1].positions[-1]-guide.length),1e-12)

    def test_contact_loss_rejected(self):
        guide=m.Guide(); arc=m.g.a.State(0,guide.length/1.001,(1.001,)*16,(10.,)*16,0)
        with self.assertRaises(m.ContactLoss): m.contact(guide,m.g.a.Material(),arc)

    def test_origin_moment_transforms(self):
        center=(1.,2.,3.); guide=m.Guide(center=center)
        row=m.contact(guide,m.g.a.Material(),states(guide=guide)[1])
        expected=m.g.p.p.cable.cross(center,row['force_on_cable'])
        self.assertLess(m.g.p.norm(m.g.p.sub(row['moment_about_world_origin'],expected)),1e-12)

    def test_rotated_guide(self):
        guide=m.Guide(radial=(0,1,0),axis=(1,0,0))
        row=m.contact(guide,m.g.a.Material(),states(guide=guide)[1])
        self.assertAlmostEqual(row['force_on_cable'][0],0)
        self.assertGreater(row['force_on_cable'][1],0); self.assertGreater(row['force_on_cable'][2],0)

    def test_invalid_geometry(self):
        for kw in ({'radius':0},{'angle':2*math.pi},{'axis':(1,0,0)}):
            with self.assertRaises(m.g.a.EnergyError): m.Guide(**kw)


if __name__=='__main__': unittest.main()
