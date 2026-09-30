from dataclasses import asdict,replace
import unittest
from scripts import n10_inactive_sampling as s,n10_pi_control as pi,n10_absolute_schedule as timing


class Tests(unittest.TestCase):
    def test_unqualified_batch_is_rejected_before_physical_setup(self):
        from pathlib import Path
        import tempfile
        from scripts import continue_n10_service_cycle as cycle
        with tempfile.TemporaryDirectory() as tmp,self.assertRaisesRegex(ValueError,'not qualified'):
            cycle.run(None,Path(tmp)/'unused',caliper_bank=True,controller='integral',inactive_batch_s=.05)

    def test_batched_memory_equals_every_tick_and_keeps_history(self):
        p=pi.Parameters();profile=timing.Schedule(start_s=4.);initial=pi.Memory(4.)
        history=[dict(time_s=4.+i*.01,paid_length_m=1.+i*1e-5) for i in range(6)]
        memory=initial;expected=[]
        for row in history:
            memory=memory.update(p,row['time_s'],row['paid_length_m']-1.,active=False);expected.append(memory)
        got,index,rows=s.ticks(p,initial,0,profile,4.05,history[-1]['paid_length_m'],history,length=1.,travel=.4,motion=False)
        self.assertEqual(got,memory);self.assertEqual(rows,expected);self.assertEqual(index,6)
        self.assertEqual(got.integral_N,0.)

    def test_active_skip_missing_and_duplicate_observation_reject(self):
        p=pi.Parameters();profile=timing.Schedule();m=pi.Memory(0.);rows=[dict(time_s=.01,paid_length_m=1.)]
        for history,motion,now in ((rows,True,.02),([],False,.02),(rows+rows,False,.02),(rows,False,1.)):
            with self.assertRaises(RuntimeError):s.ticks(p,m,1,profile,now,1.,history,length=1.,travel=.4,motion=motion)

    def test_actual_boundary_state_wins_over_pre_event_observation(self):
        p=pi.Parameters();profile=timing.Schedule();m=pi.Memory(0.)
        got,_,_=s.ticks(p,m,1,profile,.01,1.1,[dict(time_s=.01,paid_length_m=7.)],length=1.,travel=.4,motion=False)
        self.assertAlmostEqual(got.error_m,.1)

    def test_charge_duration_translates_every_later_phase_and_serializes(self):
        a=timing.Schedule(start_s=2.);b=replace(a,charge_before_release_s=3.)
        for key in ('release','motion_start','motion_end','motor_stop','unload_start','isolation_request','end'):
            self.assertAlmostEqual(getattr(b,key)-getattr(a,key),2.8)
        self.assertEqual(timing.Schedule(**asdict(b)),b)


if __name__=='__main__':unittest.main()
