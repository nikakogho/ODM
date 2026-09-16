import unittest
from dataclasses import replace
import numpy as np
from scripts import carrier_material_port as p,ale_flux_reel as reel

class CarrierMaterialPortTests(unittest.TestCase):
    def test_open_energy_linear_and_angular_momentum(self):
        rng=np.random.default_rng(708);m=p.Model(drum_center=(.12,-.1,.03),outlet=(.1,.2,-.04),axis=(0.,.6,.8),gravity=(.3,-9.81,.1))
        for _ in range(30):
            q=rng.normal(size=9)*.2;q[6]=float(rng.uniform(.5,24.));v=rng.normal(size=9)*.3;g=np.array([1.01,.04,.03]);traction=rng.normal(size=3)*2;extra=np.zeros(9);extra[7:]=[.01,-.02]
            force,port=p.port(m,q,v,g,traction,.1,extra);acc,r=p.acceleration(m,q,v,force);eps=1e-6
            a=p.inventory(m,q+eps*v,v+eps*acc);b=p.inventory(m,q-eps*v,v-eps*acc)
            energy=(a['energy']-b['energy'])/(2*eps);self.assertAlmostEqual(energy,port['boundary_energy_rate'],delta=2e-6);self.assertLess(abs(port['power_identity_error']),1e-12);self.assertLess(abs(r['energy_identity_error']),1e-10)
            body_gravity=(m.dry_mass+m.density*(m.total_length-q[6]))*np.array(m.gravity);transfer=traction-port['mass_outflow']*port['material_velocity']
            np.testing.assert_allclose((a['momentum']-b['momentum'])/(2*eps),transfer+body_gravity,atol=1e-7,rtol=1e-8)
            rotation,*_=p.frames(m,q);center=q[:3]+rotation@np.array(m.drum_center)
            torque=np.cross(port['position'],transfer)+np.cross(q[:3],m.dry_mass*np.array(m.gravity))+np.cross(center,m.density*(m.total_length-q[6])*np.array(m.gravity))
            np.testing.assert_allclose((a['angular_momentum']-b['angular_momentum'])/(2*eps),torque,atol=1e-7,rtol=1e-8)

    def test_translation_reduction_recovers_existing_reel(self):
        rng=np.random.default_rng(522)
        for u in (-.3,0.,.3):
            m=p.Model(outlet=(0.,0.,0.),drum_center=(0.,0.,0.),drum_axial_inertia=.001,core_radius=.05,gravity=(0.,-9.81,0.));q=np.zeros(9);q[6]=1.;v=np.zeros(9);v[:3]=rng.normal(size=3)*.1;v[6]=u
            mechanical=reel.Model(cells=8,dry_mass=m.dry_mass,material=reel.f.Material(m.ea,m.density),radius=m.core_radius,dry_inertia=m.drum_axial_inertia,winding=reel.storage.Winding(),gravity=m.gravity)
            y=reel.initial(mechanical,speed=u,gradient=(1.02,.03,.01),velocity=tuple(v[:3]));dy,row=reel.evaluate(mechanical,y);g=y[14:17];potential=float(reel.f.batch_law(mechanical.material,g[None,:])[1][0]);traction=row['endpoint_tractions'][0]+row['outlet_numerical_force']
            force,_=p.port(m,q,v,g,traction,potential);acc,_=p.acceleration(m,q,v,force,active=[0,1,2,6])
            np.testing.assert_allclose(acc[:3],dy[3:6],atol=1e-10);self.assertAlmostEqual(acc[6],dy[7],delta=1e-8)

    def test_invalid_inputs_and_active_set(self):
        m=p.Model();q=np.zeros(9);q[6]=1.;v=np.zeros(9)
        for active in ([0,0],[10],[],[1.5]):
            with self.assertRaises(ValueError):p.acceleration(m,q,v,np.zeros(9),active)
        with self.assertRaises(ValueError):p.port(m,q,v,[0.,0.,0.],[0.,0.,0.],0.)
        with self.assertRaises(ValueError):p.inventory(replace(m,person_mass=120.),q,v)

    def test_inventory_matches_closed_variational_reference(self):
        rng=np.random.default_rng(390);m=p.Model(cells=3,drum_center=(.1,.2,-.1),outlet=(.2,-.1,.03))
        for _ in range(20):
            q=rng.normal(size=9)*.2;q[6]=float(rng.uniform(.5,24.));v=rng.normal(size=9)
            full=np.zeros(m.size);full[:7]=q[:7];full[-2:]=q[7:];rates=rng.normal(size=m.size);rates[:7]=v[:7];rates[-2:]=v[7:]
            rotation,*_=p.frames(m,q);outlet=q[:3]+rotation@np.asarray(m.outlet)
            for i in range(m.cells):full[7+3*i:10+3*i]=outlet+(i+1)/m.cells*q[6]*np.array([1.01,.02,.03])
            _,_,_,points,maps=p.reference.kinematics(m,full);h=q[6]/m.cells;free=.5*m.hook_mass*np.linalg.norm(maps[-1]@rates)**2
            for i in range(m.cells):
                gradient=(points[i+1]-points[i])/h
                for z in (.5-.5/np.sqrt(3),.5+.5/np.sqrt(3)):
                    mapping=(1-z)*maps[i]+z*maps[i+1];mapping[:,6]+=(1-(i+z)/m.cells)*gradient
                    free+=.25*m.density*h*np.linalg.norm(mapping@rates)**2
            whole=.5*rates@p.reference.mass(m,full)@rates;carrier=.5*v@p.mass(m,q)@v
            self.assertAlmostEqual(carrier,whole-free,delta=1e-10)

if __name__=='__main__':unittest.main()
