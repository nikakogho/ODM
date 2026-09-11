import json,unittest
from scripts import twin_articulated_receiver_restart as r,test_twin_articulated_receiver as fixture


class RestartTests(unittest.TestCase):
    def test_captured_restart_and_corrupt_topology(self):
        m,receivers,s=fixture.ReceiverTests().fixture();energy=r.c.accounted(m,receivers,s);s=r.c.step(m,receivers,s,.0001)
        commands=[dict(time=0.,requests=[0.,0.],clutch_capacities=[0.,0.],brake_capacities=[0.,0.],isolated=False)]
        packet=r.pack(m,receivers,s,commands,1e-5,energy)
        restored,_,dt,_=r.unpack(m,receivers,r.nested.common.canonical(packet));self.assertEqual(s,restored)
        self.assertEqual(r.c.step(m,receivers,s,dt),r.c.step(m,receivers,restored,dt))
        packet=json.loads(r.nested.common.canonical(packet));packet['payload']['attachments'][0]['crossed']=False
        packet['sha256']=r.nested.common.digest(packet['payload'])
        with self.assertRaises(ValueError):r.unpack(m,receivers,r.nested.common.canonical(packet))


if __name__=='__main__':unittest.main()
