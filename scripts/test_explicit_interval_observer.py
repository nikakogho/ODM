import json,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from scripts import explicit_interval_observer as o,receiver_design_inputs as inputs


def fake_advance(*args,**kwargs):
    return solve_ivp()  # injected dependency, deliberately not a module global


class Tests(unittest.TestCase):
    def setUp(self):
        self.model=inputs.parse(Path('work/r30-initial-parameter-checks-v4/tilted_equipment_compact-design.json').read_bytes())[0]
        raw=json.loads(Path('work/r30-explicit-tilted-50ms-v1/1e-08.json').read_text())['samples'][5]
        self.state=o.motion.State(**{**raw,'physical':tuple(raw['physical']),'modes':tuple(raw['modes']),'events':()})

    def capture(self,event=False):
        lock=o.phase.static.Sticking(self.model.base.drive.mechanical.carrier,np.array(self.state.physical[:9]),np.array(self.state.physical[9:18]),clutch=True,brake=False)
        size=2*len(lock.active)+len(self.state.physical)-18+1
        result=SimpleNamespace(t=np.array([0.,.005]),t_events=[np.array([.002]) if event else np.array([])],sol=lambda t:np.zeros(size))
        with patch.object(o.phase,'advance',fake_advance),patch.object(o.phase,'solve_ivp',return_value=result):
            advance,trace=o.observer(self.model,self.state)
            advance.__globals__['interval'].advance()
        return trace

    def test_dense_reconstruction_and_no_alias(self):
        times,physical=self.capture()()
        np.testing.assert_allclose(physical(.002),self.state.physical,atol=1e-14,rtol=0.)
        a=physical(0.);a[0]=999.;self.assertNotEqual(physical(0.)[0],999.)
        for t in (-.001,.006,float('nan')):
            with self.assertRaises(ValueError):physical(t)

    def test_eventful_trace_refused(self):
        with self.assertRaisesRegex(ValueError,'event-free'):self.capture(True)()

    def test_unrun_trace_and_unknown_modes_refused(self):
        _,trace=o.observer(self.model,self.state)
        with self.assertRaises(ValueError):trace()
        with self.assertRaises(ValueError):o.observer(self.model,o.motion.State(self.state.physical))


if __name__=='__main__':unittest.main()
