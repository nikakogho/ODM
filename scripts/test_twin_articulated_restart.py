import copy,json,unittest
from scripts import twin_articulated_restart as r,test_twin_articulated_drive as fixture


class RestartTests(unittest.TestCase):
    def packet(self):
        m=fixture.ArticulatedDriveTests().model();start=r.h.State(r.h.drive.initial(m));energy=r.h.accounted(m,start)
        s=r.h.step(m,start,1e-5,clutch_capacities=(10.,10.),brake_capacities=(10.,10.),requests=(-10.,20.))
        commands=[dict(time=0.,requests=[-10.,20.],clutch_capacities=[10.,10.],brake_capacities=[10.,10.],isolated=False)]
        return m,s,r.pack(m,s,commands,1e-5,energy)

    def test_exact_restart_and_next_interval(self):
        m,s,packet=self.packet();restored,commands,dt,energy=r.unpack(m,r.common.canonical(packet))
        self.assertEqual(s,restored)
        kwargs={k:v for k,v in commands[0].items() if k!='time'}
        self.assertEqual(r.h.step(m,s,dt,**kwargs),r.h.step(m,restored,dt,**kwargs))

    def test_rehashed_corruption_is_rejected(self):
        m,s,packet=self.packet();packet=json.loads(r.common.canonical(packet))
        def reject(change):
            bad=copy.deepcopy(packet);change(bad['payload']);bad['sha256']=r.common.digest(bad['payload'])
            with self.assertRaises(ValueError):r.unpack(m,r.common.canonical(bad))
        reject(lambda p:p['state']['drive']['q'].pop())
        reject(lambda p:p['state']['drive'].__setitem__('environment_heat',-1.))
        reject(lambda p:p['sources'].clear())
        reject(lambda p:p['schedule'][0].__setitem__('isolated',1))
        reject(lambda p:p['state'].__setitem__('modes',[2,2,2,2]))


if __name__=='__main__':unittest.main()
