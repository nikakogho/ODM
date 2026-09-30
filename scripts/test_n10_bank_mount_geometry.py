from dataclasses import replace
import copy,json,unittest
from pathlib import Path
import numpy as np
from scripts import n10_bank_mount_geometry as a


class Tests(unittest.TestCase):
    def fixture(self,corrected=True):
        c=json.loads(Path('work/n09-swivel-next-mesh-v3/100.json').read_bytes())['input']
        if corrected:c['package']=json.loads(Path('work/n10-caliper-geometry-screen-v1/candidate.json').read_bytes())
        m,_,_,report=a.assembly.build(c)
        mounts=[dict(component=r['name'],position_component_m=[0.,0.,-(5.352-5.060)*.0254/2],axis_component=[0.,1.,0.],piston_density_kg_m3=2700.,stroke_bounds_m=[-.001,.003]) for r in c['package']['components'] if r['group']=='caliper']
        return c,m,report,a.bank.Parameters(),mounts

    def test_owned_local_to_principal_mapping_and_cylinder_fit(self):
        c,m,report,p,mounts=self.fixture();pistons_before=m.mechanical.dry_mass
        b,port,checks=a.build(c,m,report,p,mounts);self.assertEqual(b.active_calipers,(0,1));self.assertEqual(len(checks),4)
        self.assertEqual(m.mechanical.dry_mass,pistons_before);self.assertEqual(port.masses,(.25,)*4)
        P=np.array(report['carrier_principal_to_assembly']);O=np.array(report['carrier_origin_assembly_m'])
        for mount,offset,axis in zip(mounts,port.offsets,port.axes):
            row=next(r for r in c['package']['components'] if r['name']==mount['component']);R=np.array(row['rotation'])
            np.testing.assert_allclose(O+P@offset,np.array(row['center_m'])+R@mount['position_component_m'],atol=1e-15)
            np.testing.assert_allclose(P@axis,R@mount['axis_component'],atol=1e-15)
        self.assertTrue(all(min(r['envelope_clearance_m'])>0 for r in checks))

    def test_old_undersized_calipers_rejected(self):
        with self.assertRaisesRegex(ValueError,'exceeds caliper proxy'):a.build(*self.fixture(False))

    def test_wrong_owner_duplicate_insufficient_travel_and_mass_rejected(self):
        for kind in ('owner','duplicate','stroke','axis','mass','active','moving'):
            c,m,r,p,mounts=self.fixture()
            if kind=='owner':mounts[0]['component']='left_motor'
            elif kind=='duplicate':mounts[1]['component']=mounts[0]['component']
            elif kind=='stroke':mounts[0]['stroke_bounds_m']=[0.,.001]
            elif kind=='axis':mounts[0]['axis_component']=[0.,2.,0.]
            elif kind=='mass':p=replace(p,supply=replace(p.supply,caliper=replace(p.supply.caliper,piston_mass=10.)))
            elif kind=='active':p=replace(p,active_calipers=(2,3))
            else:c['traverse']['moving_components'].append(mounts[0]['component'])
            with self.subTest(kind=kind),self.assertRaises(ValueError):a.build(c,m,r,p,mounts)


if __name__=='__main__':unittest.main()
