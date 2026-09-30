import copy,json,unittest
from dataclasses import asdict
from pathlib import Path
import numpy as np
from scripts import n04_model as a


class Tests(unittest.TestCase):
    def fixture(self):
        c=a.reference();c['package']=json.loads(Path('work/n10-caliper-geometry-screen-v1/candidate.json').read_bytes())
        # Retain the derived package's active rope inventory contract.
        p=json.loads(a.restart.canonical(asdict(a.d.bank_law.Parameters())));p.pop('piston_axes_local')
        mounts=[dict(component=r['name'],position_component_m=[0.,0.,-(5.352-5.060)*.0254/2],axis_component=[0.,1.,0.],piston_density_kg_m3=2700.,stroke_bounds_m=[-.001,.003]) for r in c['package']['components'] if r['group']=='caliper']
        c['caliper_bank']=dict(parameters=p,mounts=mounts)
        return c

    def test_named_bank_and_actual_pose_gravity(self):
        c=self.fixture();c['gravity_m_s2']=[1.,-9.,2.]
        m,e,s,r=a.build(c);g=m.caliper_bank.supply.caliper
        for i,mount in enumerate(c['caliper_bank']['mounts']):
            row=next(x for x in c['package']['components'] if x['name']==mount['component'])
            acc=np.array(c['gravity_m_s2'])@np.array(row['rotation'])@mount['axis_component']
            self.assertAlmostEqual(a.d.bank_gravity(m,s.drive.q)[i],acc,places=12)
            self.assertAlmostEqual(s.drive.bank_state[7+8*i],(g.piston_mass*acc-g.spring_preload)/(g.spring_stiffness+g.pad_stiffness),places=14)
        self.assertFalse(r['caliper_bank']['moving_bank_enabled'])

    def test_size_and_pose_edit_regenerate_mounts(self):
        c=self.fixture();m,_,_,r=a.build(c)
        changed=copy.deepcopy(c);row=next(x for x in changed['package']['components'] if x['name']==changed['caliper_bank']['mounts'][0]['component'])
        row['center_m'][0]+=.02;row['dimensions_m'][0]*=1.1
        mm,_,_,rr=a.build(changed)
        self.assertNotEqual(r['caliper_bank']['mounts']['offsets'],rr['caliper_bank']['mounts']['offsets'])
        self.assertNotEqual(m.mechanical.dry_inertia,mm.mechanical.dry_inertia)
        self.assertEqual(m.mechanical.dry_mass,mm.mechanical.dry_mass)

    def test_restart_roundtrip_and_invalid_inputs(self):
        c=self.fixture();m,e,s,r=a.build(c)
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,
                       bank_controls=[asdict(x) for x in s.drive.bank_controls],bank_regulator_fault='healthy')]
        packet=a.pack(c,m,e,s,schedule,1e-6,a.energy(m,e,s));restored=a.unpack(a.restart.canonical(packet))
        self.assertEqual(restored[1],m);self.assertEqual(restored[3],s)
        for error in ('axes','old_proxy','aggregate','invalid_count','missing_supply_field'):
            bad=copy.deepcopy(c)
            if error=='axes':bad['caliper_bank']['parameters']['piston_axes_local']=[[0.,1.,0.]]*4
            elif error=='old_proxy':
                for row in bad['package']['components']:
                    if row['group']=='caliper':row['dimensions_m']=[.09,.09,.08]
            elif error=='aggregate':bad['pneumatic']=asdict(a.d.pneumatic_law.Brake())
            elif error=='invalid_count':bad['caliper_bank']['parameters']['supply']['count']='4'
            else:bad['caliper_bank']['parameters']['supply'].pop('count')
            with self.subTest(error=error),self.assertRaises(ValueError):a.build(bad)

    def test_explicit_sealed_moving_bank_uses_named_mounts(self):
        c=self.fixture();c['caliper_bank']['moving_pistons']=True
        with self.assertRaisesRegex(ValueError,'sealed'):a.build(c)
        p=c['caliper_bank']['parameters']['supply'];p['regulator_area']=0.
        p['caliper']['supply_area']=p['caliper']['vent_area']=0.
        m,e,s,r=a.build(c)
        self.assertEqual(asdict(m.pneumatic_mount),r['caliper_bank']['mounts'])
        self.assertTrue(r['caliper_bank']['moving_bank_enabled']);self.assertEqual(r['caliper_bank']['required_fixed_housing_coordinates'],[])
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,
                       bank_controls=[asdict(x) for x in s.drive.bank_controls],bank_regulator_fault='healthy')]
        packet=a.pack(c,m,e,s,schedule,1e-6,a.energy(m,e,s));self.assertEqual(a.unpack(a.restart.canonical(packet))[1],m)
        c['caliper_bank']['moving_pistons']='yes'
        with self.assertRaises(ValueError):a.build(c)

    def test_finite_body_inputs_own_all_calipers_and_roundtrip(self):
        c=self.fixture();m0,_,_,_=a.build(c)
        c['caliper_bank']['parameters']['bodies']={'capacity_J_K':[100.,200.,300.,400.],'ambient_conductance_W_K':[0.,.1,.2,.3]}
        m,e,s,_=a.build(c);p=m.caliper_bank
        self.assertEqual(m.mechanical,m0.mechanical)
        self.assertEqual(p.bodies.capacity_J_K,(100.,200.,300.,400.))
        self.assertEqual(s.drive.bank_state[p.body_start:],(0.,)*5)
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,
                       bank_controls=[asdict(x) for x in s.drive.bank_controls],bank_regulator_fault='healthy')]
        packet=a.pack(c,m,e,s,schedule,1e-6,a.energy(m,e,s));restored=a.unpack(a.restart.canonical(packet))
        self.assertEqual(restored[1],m);self.assertEqual(restored[3],s)
        for values in ([100.]*3,[100.,100.,100.,-1.],[100.,100.,100.,float('nan')]):
            bad=copy.deepcopy(c);bad['caliper_bank']['parameters']['bodies']['capacity_J_K']=values
            with self.assertRaises(ValueError):a.build(bad)


if __name__=='__main__':unittest.main()
