import json,unittest
from dataclasses import replace
from scripts import body_hybrid_restart as r,body_hybrid_join as h,body_drive_join as d,test_body_drive_join as fixture


class RestartTests(unittest.TestCase):
    def fixture(self):
        m=fixture.DriveBodyTests().model();base=d.initial(m);v=list(base.v);v[m.mechanical.mechanical.size-1]=-.1;s=h.State(replace(base,v=tuple(v)));energy=h.accounted(m,s)
        for _ in range(20):s=h.step(m,s,1e-5,1.,0.)
        schedule=[dict(time=0.,request=0.,clutch_capacity=1.,brake_capacity=0.,isolated=False),dict(time=.001,request=0.,clutch_capacity=0.,brake_capacity=1.,isolated=True)]
        return m,s,r.pack(m,s,schedule,1e-5,energy)

    def test_exact_roundtrip_including_events_heat_and_future_commands(self):
        m,s,packet=self.fixture();restored,schedule,dt,energy=r.unpack(m,r.common.canonical(packet));self.assertEqual(restored,s);self.assertEqual(schedule,packet['payload']['schedule'])
        self.assertEqual(h.step(m,s,dt,1.,0.),h.step(m,restored,dt,1.,0.));self.assertEqual(energy,packet['payload']['energy_reference'])

    def test_digest_and_rehashed_semantic_corruption_rejected(self):
        m,s,packet=self.fixture();p=packet['payload']
        for mutate in (lambda x:x['state']['drive'].update(clutch_heat=-1.),lambda x:x['state'].update(modes=[0,0]),lambda x:x.update(sources={}),lambda x:x['state']['events'][-1].update(time=10.),lambda x:x['schedule'][1].update(time=-1.),lambda x:x['state']['drive'].pop('brake_heat')):
            clone=json.loads(r.common.canonical(packet));mutate(clone['payload']);clone['sha256']=r.common.digest(clone['payload'])
            with self.assertRaises(ValueError):r.unpack(m,r.common.canonical(clone))
        packet['sha256']='bad'
        with self.assertRaises(ValueError):r.unpack(m,r.common.canonical(packet))


if __name__=='__main__':unittest.main()
