import json,math,unittest
from pathlib import Path
import numpy as np
from scripts import n03_package as package,n04_model as model


class Tests(unittest.TestCase):
    def test_relocated_candidate_retains_inventory_and_matches_radial_datum(self):
        root=Path('work/n10-caliper-geometry-screen-v1');report=json.loads((root/'summary.json').read_bytes());c=json.loads((root/'candidate.json').read_bytes())
        old=json.loads(Path('work/n09-swivel-next-mesh-v3/100.json').read_bytes())['input'];audit=package.audit(c)
        self.assertEqual(len(report['cases']),24);self.assertEqual(report['best']['count'],0)
        self.assertAlmostEqual(audit['total_installed_kg'],package.audit(old['package'])['total_installed_kg'],delta=1e-10)
        shift=(5.352-5.060)*.0254/2
        for row in c['components']:
            if row['group']!='caliper':continue
            R=np.array(row['rotation']);np.testing.assert_allclose(R.T@R,np.eye(3),atol=1e-15)
            disc=next(r for r in c['components'] if r['name']==row['name'].split('_')[0]+'_disc')
            pad=np.array(row['center_m'])-shift*R[:,2];distance=np.linalg.norm((pad-np.array(disc['center_m']))[[0,2]])
            self.assertAlmostEqual(distance,c['drum']['disc_diameter_m']/2-.870*.0254,delta=1e-15)
            self.assertAlmostEqual(row['dimensions_m'][0],5.060*.0254);self.assertAlmostEqual(row['dimensions_m'][2],5.352*.0254)
        updated={**old,'package':c};m,_,_,r=model.build(updated)
        self.assertAlmostEqual(r['total_mass_kg'],120.+audit['total_installed_kg'],delta=1e-10)
        self.assertFalse(report['package_qualified'])


if __name__=='__main__':unittest.main()
