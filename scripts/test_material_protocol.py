import unittest
from scripts import material_protocol as p
from work.material_runtime import contract as c,controller
from simulation.src.odm_sim.r30_winding_inputs import reference


class ProtocolTests(unittest.TestCase):
    def test_fault_schedule_remains_active_after_restart_time(self):
        protocol=p.Protocol(isolate_at=1.,brake_fault_at=2.,brake_fault_capacity=.1)
        command=dict(brake=10.,capacity=10.,request=-100.)
        self.assertFalse(protocol.controls(.9,command)['isolated'])
        self.assertTrue(protocol.controls(1.,command)['isolated'])
        self.assertEqual(protocol.controls(3.,command)['brake'],.1)
        self.assertEqual(command['brake'],10.)
        self.assertAlmostEqual(protocol.event_limit(.9,.2),.1)
        self.assertEqual(protocol.event_limit(3.,.2),.2)

    def test_protocol_round_trip_retains_reference_and_all_controls(self):
        e=c.world.Environment();m=c.world.drive.Model(c.world.drive.mechanical.Model(),c.world.drive.electrical.from_inputs(reference()))
        s=c.world.initial(e,m);cs=controller.State();data=c.inputs(e,m,controller.Parameters(),'Synthetic protocol test')
        protocol=p.Protocol(isolate_at=0.,distance_error=.02)
        *_,out,energy=p.loads(p.dumps(data,s,cs,protocol,123.))
        self.assertEqual(out,protocol);self.assertEqual(energy,123.)
        self.assertTrue(out.controls(s.drive.time,dict(brake=0.))['isolated'])

    def test_invalid_numerics_rejected(self):
        for changes in (dict(cfl=.1),dict(dt_cap=0.),dict(isolate_at=-1.),dict(brake_fault_capacity=-1.)):
            with self.assertRaises(ValueError):p.Protocol(**changes)

    def test_physical_continuation_after_isolation_is_exact(self):
        w=c.world;e=w.Environment();m=w.drive.Model(w.drive.mechanical.Model(),w.drive.electrical.from_inputs(reference()),'compiled')
        s=w.initial(e,m);cs=controller.State();data=c.inputs(e,m,controller.Parameters(),'Synthetic fault restart test')
        protocol=p.Protocol(isolate_at=3e-6)
        def advance(state,settings,count):
            for _ in range(count):state=w.step(e,m,state,1e-6,**settings.controls(state.drive.time,dict(brake=0.,capacity=0.,request=0.)))
            return state
        mid=advance(s,protocol,5)
        _,ee,mm,_,restored,_,pp,_=p.loads(p.dumps(data,mid,cs,protocol,float(w.accounted(e,m,s))))
        self.assertEqual(advance(s,protocol,10),advance(restored,pp,5))


if __name__=='__main__':unittest.main()
