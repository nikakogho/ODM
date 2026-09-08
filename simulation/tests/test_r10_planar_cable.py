import math
import unittest
from simulation.src.odm_sim import r10_planar_cable as m


class PlanarTests(unittest.TestCase):
    def test_freefall_while_transporting_material(self):
        d=m.Model(cells=8); s=m.State(0,1,tuple((i*.99/8,1.) for i in range(9)),((0.,0.),)*9)
        initial=m.evaluate(d,s)
        for _ in range(100): s=m.step(d,s,.0001,wa=-.1,wb=.2)
        row=m.evaluate(d,s,wa=-.1,wb=.2)
        for i,(p,v) in enumerate(zip(s.positions,s.velocities)):
            self.assertAlmostEqual(p[0],.99*(s.a+(s.b-s.a)*i/8),places=10)
            self.assertAlmostEqual(p[1],1-.5*9.80665*.01**2,places=10)
            self.assertAlmostEqual(v[1],-9.80665*.01,places=10)
        self.assertAlmostEqual(row['mass'],d.rho*(s.b-s.a))
        self.assertLess(abs(row['energy']-initial['energy']-s.work-s.transport_energy+s.heat),1e-10)
        self.assertLess(max(abs(x-y) for x,y in zip(row['momentum'],s.impulse)),1e-10)

    def test_1d_discrete_wave_reduction(self):
        n=8; d=m.Model(cells=n,gravity=(0.,0.),viscosity=0,pinned=(True,True))
        s=m.State(0,1,tuple((1.02*i/n+.001*math.sin(math.pi*i/n),0.) for i in range(n+1)),((0.,0.),)*(n+1))
        initial=m.evaluate(d,s)['energy']
        for _ in range(1000): s=m.step(d,s,.0001)
        omega=2*math.sqrt(d.ea/d.rho)*n*math.sin(math.pi/(2*n))
        expected=[1.02*i/n+.001*math.sin(math.pi*i/n)*math.cos(omega*.1) for i in range(n+1)]
        self.assertLess(max(abs(p[0]-x) for p,x in zip(s.positions,expected)),1e-10)
        self.assertEqual(max(abs(p[1]) for p in s.positions),0)
        self.assertLess(abs(m.evaluate(d,s)['energy']-initial),1e-10)

    def test_elastic_catenary_force_converges(self):
        errors=[]
        for n in (8,16,32,64):
            d=m.Model(cells=n,pinned=(True,True)); weight=d.rho*9.80665; h=1.
            p=[]
            for i in range(n+1):
                s=i/n-.5
                p.append((h/weight*math.asinh(weight*s/h)+h*s/d.ea,
                          .3+(math.sqrt(h*h+(weight*s)**2)-h)/weight+weight*s*s/(2*d.ea)))
            state=m.State(0,1,tuple(p),((0.,0.),)*(n+1))
            row=m.evaluate(d,state); errors.append(float(max(abs(row['acceleration'][1:-1]).ravel())))
        self.assertTrue(all(b<a*.3 for a,b in zip(errors,errors[1:])))

    def test_floor_contact_is_passive(self):
        d=m.Model(cells=8,gravity=(0.,0.),floor=0.)
        s=m.State(0,1,tuple((.99*i/8,-.001) for i in range(9)),((0.,-.2),)*9)
        initial=m.evaluate(d,s)['energy']
        for _ in range(100): s=m.step(d,s,.00001,wa=-.01,wb=.01)
        row=m.evaluate(d,s,wa=-.01,wb=.01)
        self.assertGreater(s.heat,0); self.assertGreater(row['contact_force'][1],0)
        self.assertLess(abs(row['energy']-initial-s.work-s.transport_energy+s.heat),1e-8)

    def test_pin_and_domain_constraints(self):
        d=m.Model(cells=8,pinned=(True,True)); s=m.State(0,1,tuple((i/8,1.) for i in range(9)),((0.,0.),)*9)
        with self.assertRaises(m.EnergyError): m.step(d,s,.0001,wa=.1)
        with self.assertRaises(m.EnergyError): m.step(d,s,1)

    def test_remap_does_not_create_kinetic_or_strain_energy(self):
        d=m.Model(cells=16,gravity=(0.,0.),viscosity=0.)
        s=m.State(0,1,tuple((1.03*i/16,.01*math.sin(i)) for i in range(17)),tuple((.1*math.cos(i),.1*math.sin(i)) for i in range(17)))
        initial=m.evaluate(d,s)
        for a,b in ((-.001,1.001),(.001,.999),(-.001,.999),(.001,1.001)):
            t=m.remap(d,s,a,b); row=m.evaluate(d,t)
            self.assertGreaterEqual(initial['energy']+t.transport_energy-row['energy'],-1e-12)
            self.assertLess(max(abs(row['momentum']-initial['momentum']-t.impulse)),1e-12)


if __name__=='__main__': unittest.main()
