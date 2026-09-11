import unittest,json
from scripts import dual_receiver_restart as r,dual_receiver as c,test_dual_receiver as fixture


class DualRestartTests(unittest.TestCase):
    def packet(self):
        m,receivers,s=fixture.DualReceiverTests().fixture();energy=c.accounted(m,receivers,s);s=c.step(m,receivers,s,.0001);commands=[dict(time=0.,requests=[0.,0.],clutch_capacities=[0.,0.],brake_capacities=[0.,0.],isolated=False)];return m,receivers,s,r.pack(m,receivers,s,commands,.0001,energy)

    def test_exact_receiver_restart_and_next_interval(self):
        m,receivers,s,packet=self.packet();restored,commands,dt,energy=r.unpack(m,receivers,r.nested.common.canonical(packet));self.assertEqual(s,restored);self.assertEqual(c.step(m,receivers,s,dt),c.step(m,receivers,restored,dt))

    def test_rehashed_attachment_corruption_rejected(self):
        m,receivers,s,packet=self.packet()
        for mutate in (lambda p:p['attachments'][0].update(fracture_heat=1.),lambda p:p['attachments'][1].update(anchor=None),lambda p:p['attachments'][0]['events'][0].update(line=1),lambda p:p['attachments'][0]['events'][0].update(time=10.),lambda p:p.update(sources={})):
            altered=json.loads(r.nested.common.canonical(packet));mutate(altered['payload']);altered['sha256']=r.nested.common.digest(altered['payload'])
            with self.assertRaises(ValueError):r.unpack(m,receivers,r.nested.common.canonical(altered))


if __name__=='__main__':unittest.main()
