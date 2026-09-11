import unittest,json
from dataclasses import replace
import numpy as np
from scripts import twin_hybrid_restart as r,twin_hybrid as h,two_drive_circuit as d,test_two_drive_circuit as fixture


class TwinRestartTests(unittest.TestCase):
    def packet(self):
        m=fixture.TwoDriveTests().model();s=d.initial(m);v=np.array(s.v);v[m.mechanical.indices(0)[-1]]=.001;s=h.State(replace(s,v=tuple(v)));energy=h.accounted(m,s);s=h.step(m,s,.0001,clutch_capacities=(1.,0.))
        commands=[dict(time=0.,requests=[0.,0.],clutch_capacities=[1.,0.],brake_capacities=[0.,0.],isolated=False),dict(time=.001,requests=[-10.,20.],clutch_capacities=[0.,0.],brake_capacities=[0.,0.],isolated=True)]
        return m,s,r.pack(m,s,commands,.0001,energy)

    def test_complete_roundtrip_and_identical_next_interval(self):
        m,s,packet=self.packet();restored,commands,dt,energy=r.unpack(m,r.common.canonical(packet));self.assertEqual(s,restored);self.assertEqual(h.step(m,s,dt,clutch_capacities=(1.,0.)),h.step(m,restored,dt,clutch_capacities=(1.,0.)));self.assertEqual(commands,packet['payload']['schedule']);self.assertEqual(energy,packet['payload']['energy_reference'])

    def test_rehashed_corruption_cannot_skip_physical_checks(self):
        m,s,packet=self.packet()
        mutations=(lambda p:p.update(sources={}),lambda p:p['state']['drive'].update(friction_heat=[-1.,0.,0.,0.]),lambda p:p['state'].update(modes=[2,2,2,2]),lambda p:p['state']['events'][0].update(time=5.),lambda p:p['schedule'][0].update(requests=[True,0.]),lambda p:p['state']['drive']['q'].__setitem__(m.mechanical.indices(0)[6],-1.),lambda p:p['state']['drive'].pop('environment_heat'))
        for change in mutations:
            altered=json.loads(r.common.canonical(packet));change(altered['payload']);altered['sha256']=r.common.digest(altered['payload'])
            with self.assertRaises(ValueError):r.unpack(m,r.common.canonical(altered))
        packet['sha256']='bad'
        with self.assertRaises(ValueError):r.unpack(m,r.common.canonical(packet))


if __name__=='__main__':unittest.main()
