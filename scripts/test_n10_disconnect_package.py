"""Explicit two-sided clutch inventory; no fabricated-fit or runtime claim."""
import copy,json,unittest
from pathlib import Path
import numpy as np
from work import n10_disconnect_package_candidate as c


class Tests(unittest.TestCase):
    def fixture(self):
        return [json.loads(Path(p).read_bytes()) for p in ('work/n10-air-package-screen-v2/candidate.json','simulation/configs/n10-ogura-disconnect-comparator.json')]

    def test_mass_parent_and_two_rotor_owners(self):
        parent,part=self.fixture();saved=copy.deepcopy(parent);doc,r=c.build(parent,part)
        self.assertEqual(parent,saved);self.assertEqual(doc['air_inventory'],parent['air_inventory'])
        self.assertAlmostEqual(r['total_installed_kg']-c.package.audit(parent)['total_installed_kg'],2*part['candidates'][0]['mass_kg'],places=12)
        names=[x['name'] for x in doc['components']]
        self.assertEqual(len(names),len(set(names)))
        for side in ('left','right'):
            self.assertIn(side+'_interface_support_allowance',names)
            change=next(x for x in r['changes'] if x['side']==side)
            self.assertGreater(change['input_inertia_kg_m2'],0.);self.assertGreater(change['output_inertia_kg_m2'],0.)
        self.assertFalse(r['complete_BOM']);self.assertFalse(r['hardware_qualified']);self.assertFalse(r['price_known'])

    def test_ordered_coaxial_geometry_and_preserved_upstream_spacing(self):
        parent,part=self.fixture();doc,r=c.build(parent,part);before={x['name']:x for x in parent['components']};after={x['name']:x for x in doc['components']}
        for side in ('left','right'):
            sequence=['drum','interface_support_allowance','hub_bearings_disconnect','limiter','gear','motor']
            for first,second in zip(sequence,sequence[1:]):
                a,b=after[side+'_'+first],after[side+'_'+second]
                self.assertGreaterEqual(b['center_m'][1]-b['dimensions_m'][1]/2-(a['center_m'][1]+a['dimensions_m'][1]/2),-1e-12)
                np.testing.assert_array_equal(np.array(a['center_m'])[[0,2]],np.array(b['center_m'])[[0,2]])
            deltas=[after[side+'_'+k]['center_m'][1]-before[side+'_'+k]['center_m'][1] for k in ('limiter','gear','motor')]
            np.testing.assert_allclose(deltas,deltas[0],atol=1e-14)
        self.assertEqual(len(r['changed_part_proxy_overlaps']),2)

    def test_invalid_duplicate_and_unsupported_topology_rejected(self):
        parent,part=self.fixture();doc,_=c.build(parent,part)
        with self.assertRaises(ValueError):c.build(doc,part)
        for value in (0.,-1.,float('nan')):
            with self.assertRaises(ValueError):c.build(parent,part,value)
        bad=copy.deepcopy(parent);next(r for r in bad['components'] if r['name']=='left_motor')['center_m'][0]+=.01
        with self.assertRaises(ValueError):c.build(bad,part)

    def test_belt_clear_relocation_is_not_a_free_or_complete_mount(self):
        parent,part=self.fixture();_,old=c.build(parent,part);doc,new=c.build(parent,part,past_belt=True)
        self.assertEqual(len(old['changed_part_oriented_box_overlaps']),2)
        self.assertEqual(new['changed_part_proxy_overlaps'],[])
        self.assertEqual(new['changed_part_oriented_box_overlaps'],[])
        for row in new['changes']:
            self.assertAlmostEqual(row['upstream_shift_m'],.113)
            self.assertAlmostEqual(row['unresolved_additional_bridge_span_m'],.044)
        self.assertEqual(new['total_installed_kg'],old['total_installed_kg'])
        self.assertFalse(new['complete_BOM'])


if __name__=='__main__':unittest.main()
