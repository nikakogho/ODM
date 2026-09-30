"""Inventory scope, exact ownership and editable initial gas checks."""
import copy,json,unittest
from dataclasses import replace
from pathlib import Path
import numpy as np
from work import n10_air_package_screen as air


class Tests(unittest.TestCase):
    def fixture(self):
        return json.loads(Path('work/n10-caliper-geometry-screen-v1/candidate.json').read_bytes())

    def test_exact_once_inventory_and_no_parent_mutation(self):
        parent=self.fixture();saved=copy.deepcopy(parent)
        doc,p,old,parts=air.candidate(parent,[0.,.1,.4]);a=air.package.audit(doc)
        self.assertEqual(parent,saved);self.assertEqual(old,1.)
        self.assertNotIn('brake_release_supply',[r['name'] for r in doc['components']])
        self.assertAlmostEqual(a['total_installed_kg']-air.package.audit(parent)['total_installed_kg'],sum(r['mass_kg'] for r in parts)-old,places=12)
        gas=sum(r['mass_kg'] for r in parts if r['group']=='pneumatic_gas')
        y=np.asarray(doc['air_inventory']['initial_bank_state'])
        self.assertAlmostEqual(gas,air.bank.mass_accounted(p,y),places=14)
        self.assertEqual(len(doc['air_inventory']['gas_rows']),6)
        self.assertFalse(a['hardware_ready']);self.assertFalse(a['package_ready'])

    def test_changed_pressure_regenerates_gas_not_dry_mass(self):
        parent=self.fixture();d,p,_,parts=air.candidate(parent,[0.,.1,.4])
        pp=replace(p,supply=replace(p.supply,initial_gauge=700000.))
        dd,_,_,other=air.candidate(parent,[0.,.1,.4],parameters=pp)
        self.assertEqual([r for r in parts if r['group']!='pneumatic_gas'],[r for r in other if r['group']!='pneumatic_gas'])
        g=p.supply.caliper;expected=(p.supply.initial_gauge-pp.supply.initial_gauge)*p.supply.tank_volume/(g.gas_constant*g.ambient_temperature)
        self.assertAlmostEqual(air.package.audit(d)['total_installed_kg']-air.package.audit(dd)['total_installed_kg'],expected,places=12)

    def test_pose_gravity_changes_chamber_initial_state(self):
        parent=self.fixture();r=next(r for r in parent['components'] if r['group']=='caliper')
        r['rotation']=[[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]]
        doc,p,_,_=air.candidate(parent,[0.,.1,.4],gravity=(2.,-9.,1.))
        self.assertEqual(p.piston_axes_local[0],(-1.,0.,0.))
        g=p.supply.caliper;x=doc['air_inventory']['initial_bank_state'][7]
        self.assertAlmostEqual(x,(-2*g.piston_mass-g.spring_preload)/(g.spring_stiffness+g.pad_stiffness),places=15)

    def test_duplicates_wrong_owners_bad_pose_and_volume_rejected(self):
        parent=self.fixture();doc,p,_,_=air.candidate(parent,[0.,.1,.4])
        with self.assertRaises(ValueError):air.candidate(doc,[0.,.1,.4])
        for kind in ('duplicate','wrong_owner','gas_already','missing_caliper','stale_disc'):
            bad=copy.deepcopy(parent)
            row=next(r for r in bad['components'] if r['name']=='brake_release_supply')
            if kind=='duplicate':bad['components'].append(copy.deepcopy(row))
            elif kind=='wrong_owner':row['owner']='person_harness'
            elif kind=='gas_already':bad['components'].append(air.part('extra_gas',.01,[0,0,0],[.1,.1,.1],'test','pneumatic_gas'))
            elif kind=='missing_caliper':bad['components'].remove(next(r for r in bad['components'] if r['group']=='caliper'))
            else:next(r for r in bad['components'] if r['group']=='disc')['mass_kg']+=1
            with self.subTest(kind=kind),self.assertRaises(ValueError):air.candidate(bad,[0.,.1,.4])
        for center in ([0.,0.],[0.,float('nan'),0.]):
            with self.assertRaises(ValueError):air.candidate(parent,center)
        with self.assertRaises(ValueError):air.candidate(parent,[0.,.1,.4],parameters=replace(p,supply=replace(p.supply,tank_volume=.006)))

    def test_snapshot_cannot_be_silently_frozen_in_flowing_runtime(self):
        from scripts import n04_model
        c=n04_model.reference();c['package']=air.candidate(self.fixture(),[0.,.1,.4])[0]
        with self.assertRaisesRegex(ValueError,'variable-mass ownership'):n04_model.build(c)


if __name__=='__main__':unittest.main()
