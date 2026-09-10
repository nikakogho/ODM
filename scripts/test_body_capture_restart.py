import json,unittest
from scripts import body_capture_restart as r,test_body_capture_join as fixture


class CaptureRestartTests(unittest.TestCase):
    def test_exact_continuation_before_after_capture_miss_and_failure(self):
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=False)]
        for offset,capacity,advance in ((0.,1000.,False),(0.,1000.,True),(.1,1000.,True),(0.,1e-4,True)):
            m,target,s=fixture.CaptureBodyTests().case(offset,capacity);energy=r.c.accounted(m,target,s)
            if advance:s=r.c.step(m,target,s,1e-5)
            packet=r.pack(m,target,s,schedule,1e-5,energy);restored,commands,dt,original=r.unpack(m,target,r.r.common.canonical(packet))
            self.assertEqual(s,restored);self.assertEqual(commands,schedule);self.assertEqual(original,energy);self.assertEqual(r.c.step(m,target,s,dt),r.c.step(m,target,restored,dt))

    def test_rehashed_corrupt_history_rejected(self):
        m,target,s=fixture.CaptureBodyTests().case();s=r.c.step(m,target,s,1e-5);schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=False)];packet=r.pack(m,target,s,schedule,1e-5,r.c.accounted(m,target,s))
        for mutate in (lambda p:p['capture'].update(failed=True),lambda p:p['capture'].update(anchor=None),lambda p:p['capture'].update(fracture_heat=1.),lambda p:p['capture']['events'][0].update(radial_error=1.),lambda p:p['capture']['events'][0].update(time=1.)):
            clone=json.loads(r.r.common.canonical(packet));mutate(clone['payload']);clone['sha256']=r.r.common.digest(clone['payload'])
            with self.assertRaises(ValueError):r.unpack(m,target,r.r.common.canonical(clone))


if __name__=='__main__':unittest.main()
