import json
from pathlib import Path
import tempfile
import unittest
from scripts import n10_unilateral_payload_oracle as a,n10_held_payload_oracle as taut


class Tests(unittest.TestCase):
    def args(self,**kw):
        return dict(mass=2.,density=.3,length=1.,ea=100.,gravity=9.81,outlet=.04,x0=1.2,v0=0.,dt=.1)|kw

    def test_taut_limit_matches_independent_previous_oracle(self):
        for t in (0.,.03,.2,1.,10.):
            args=self.args(dt=t);x=a.trajectory(**args);y=taut.trajectory(**args)
            self.assertAlmostEqual(x['position'],y['position'],delta=1e-12)
            self.assertAlmostEqual(x['velocity'],y['velocity'],delta=1e-12)
            self.assertEqual(x['events'],[])

    def test_ballistic_slack_and_retension_event(self):
        args=self.args(x0=1.04,v0=-1.,dt=.05);r=a.trajectory(**args)
        g=(2.+.3/2)*9.81/(2.+.3/3)
        self.assertAlmostEqual(r['position'],1.04-.05+.5*g*.05**2)
        self.assertAlmostEqual(r['velocity'],-1.+g*.05)
        final=a.trajectory(**(args|{'dt':2/g}))
        self.assertAlmostEqual(final['position'],1.04,delta=1e-12)
        self.assertAlmostEqual(final['velocity'],1.,delta=1e-12)
        self.assertEqual(final['events'][0]['kind'],'retension')

    def test_repeated_slack_energy_and_semigroup(self):
        args=self.args(x0=1.04,v0=2.);whole=a.trajectory(**(args|{'dt':10.}))
        middle=a.trajectory(**(args|{'dt':3.14159}))
        end=a.trajectory(**(args|{'x0':middle['position'],'v0':middle['velocity'],'dt':10.-3.14159}))
        self.assertGreater(len(whole['events']),10)
        self.assertLess(abs(whole['energy_error_J']),1e-10)
        self.assertAlmostEqual(whole['position'],end['position'],delta=1e-11)
        self.assertAlmostEqual(whole['velocity'],end['velocity'],delta=1e-10)

    def test_invalid_and_folded_scope(self):
        for kw in ({'dt':-1.},{'mass':True},{'ea':float('nan')},{'gravity':0.}):
            with self.assertRaises(ValueError):a.trajectory(**self.args(**kw))
        with self.assertRaisesRegex(ValueError,'Positive axial span'):
            a.trajectory(**self.args(x0=1.04,v0=-10.,dt=.2))

    def test_artifact_contract_disabled_optional_owners(self):
        model={'mechanical':dict(cells=1,person_mass=0.,lower_mass=0.,winding_pitch=0.,guide_axial_inertia=0.,mesh_fractions=[],gravity=[9.81,0.,0.],outlet=[.04,0.,0.],hook_mass=2.,density=.3,ea=100.)}
        cp=dict(fixed=[0,1,2,3,4,5,8,9],runtime={'payload':dict(model=model,springs=[],bending={'rigidity':0.},self_contact={'enabled':False},dissipation={'air_density':0.,'strain_viscosity':0.})})
        rows=[]
        for t in (0.,.1,.2,.3):
            p=a.trajectory(**self.args(dt=t,x0=1.04,v0=2.))
            rows.append(dict(time_s=t,kind='after_brake_zero_slip' if t==0 else 'interval',modes=[0,0],paid_length_m=1.,payload_down_m=p['position'],payload_speed_m_s=p['velocity']))
        doc=dict(completed=True,failure=None,sources_unchanged=True,model=model,initial={'drive':{'q':[0.]*12,'v':[0.]*12}},frames=rows,samples=[])
        with tempfile.TemporaryDirectory() as root:
            root=Path(root);source=root/'probe.json';checkpoint=root/'checkpoint.json'
            source.write_text(json.dumps(doc));checkpoint.write_text(json.dumps(cp))
            self.assertTrue(a.run(source,checkpoint,root/'pass')['passed'])
            cp['runtime']['payload']['self_contact']['enabled']=True
            checkpoint.write_text(json.dumps(cp))
            with self.assertRaisesRegex(ValueError,'contact-free'):a.run(source,checkpoint,root/'fail')


if __name__=='__main__':unittest.main()
