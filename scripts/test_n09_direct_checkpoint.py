import json,unittest
from dataclasses import replace
from scripts import n04_model as a,n09_direct_package as package,n09_direct_checkpoint as checkpoint


def fixture():
    c=package.reference(8);m,e,s,_=a.build(c);n=m.mechanical.size
    spring=a.e.Spring(a.e.Point('world',(0.,9.,0.)),a.e.Point('hook'),0.,100000.,100.)
    e=replace(e,base=replace(e.base,springs=(*e.base.springs,spring),dissipation=replace(e.base.dissipation,strain_viscosity=20.)))
    s=replace(s,modes=(0,0),projection_work=.5,drive=replace(s.drive,mode='both',isolated=True,brake_heat=.2,clutch_heat=.3,environment_heat=.4))
    fixed=(0,2,3,4,5,n-8,n-6,n-5,n-4,n-3)
    return c,m,e,s,fixed


class Tests(unittest.TestCase):
    def test_roundtrip_all_fields_and_ledger(self):
        c,m,e,s,fixed=fixture();packet=checkpoint.pack(c,m,e,s,fixed,123.)
        C,M,E,S,F,B,phase,control,_=checkpoint.unpack(packet)
        self.assertEqual((C,M,E,S,F,B,phase,control),(c,m,e,s,fixed,123.,'supported-hold',None))

    def test_changed_sources_geometry_support_environment_phase_rejected(self):
        c,m,e,s,fixed=fixture();packet=checkpoint.pack(c,m,e,s,fixed,123.)
        for defect in ('source','model','support','receiver','phase','type'):
            obj=json.loads(packet);p=obj['payload']
            if defect=='source':p['sources']={}
            elif defect=='model':p['model']['mechanical']['carriage_mass']+=.1
            elif defect=='support':p['fixed']=[]
            elif defect=='receiver':p['environment']['base']['springs'][-1]['stiffness']*=2
            elif defect=='phase':p['phase']='direct-lifecycle'
            else:p['state']['drive']['isolated']=1
            obj['sha256']=a.restart.digest(p)
            with self.assertRaises(ValueError,msg=defect):checkpoint.unpack(json.dumps(obj))


if __name__=='__main__':unittest.main()
