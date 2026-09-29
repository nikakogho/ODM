"""Control-flow tests, deliberately mocked dynamics; not numerical witnesses."""
from dataclasses import replace,asdict
import unittest
from unittest.mock import patch
from scripts.test_n09_direct_checkpoint import fixture
from work.n09_route_development import retrieve_probe as p


class Tests(unittest.TestCase):
    def setUp(self):
        c,m,e,s,f=fixture();self.fixture=(c,m,e,s,f,{})

    def advance(self,m,e,s,dt,**kwargs):
        drive=replace(s.drive,time=s.drive.time+dt,isolated=kwargs['isolated'])
        return replace(s,drive=drive),dict(event=None,accepted_midpoint_diagnostic_peaks={'energy_error_J':0.})

    def run_case(self,end,resume=None):
        snapshots=[]
        def fresh(cells):
            if resume is not None:raise AssertionError('Resume attempted reinitialization')
            return self.fixture
        with patch.object(p.stiff,'advance',side_effect=self.advance),patch.object(p.lifecycle,'port_loads',return_value=(0.,0.)),patch.object(p.a,'energy',return_value=123.),patch('builtins.print'):
            result=p.run(end,8,fixture_factory=fresh,source_factory=lambda:{},resume_context=resume,on_boundary=snapshots.append)
        return result,snapshots[-1]

    def test_restart_crosses_release_once_without_resetting_origin_or_energy(self):
        full,_=self.run_case(1.02);prefix,ctx=self.run_case(.98);suffix,last=self.run_case(1.02,ctx)
        self.assertTrue(full['completed'] and prefix['completed'] and suffix['completed'])
        self.assertEqual(suffix['events'],full['events']);self.assertEqual(suffix['initial_state'],full['initial_state'])
        self.assertTrue(last[8]['released']);self.assertTrue(last[8]['preload_checked']);self.assertEqual(last[7],123.)
        self.assertAlmostEqual(suffix['accepted_end_s'],1.02)

    def test_isolated_restart_stays_isolated_and_preserves_event_history(self):
        prefix,ctx=self.run_case(6.);suffix,last=self.run_case(6.2,ctx)
        self.assertTrue(prefix['completed'] and suffix['completed']);self.assertTrue(suffix['final_state']['drive']['isolated'])
        self.assertEqual([e['event'] for e in suffix['events']],['preload_pass','drive_isolated'])
        self.assertEqual(ctx[6],last[6]);self.assertEqual(ctx[7],last[7])
        with self.assertRaises(ValueError):self.run_case(6.,ctx)


if __name__=='__main__':unittest.main()
