from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import run_n10_power_loss_campaign as a


class Campaign(unittest.TestCase):
    def test_order_and_failure_stopping(self):
        prefix=dict(failure=None,checks=dict(complete_samples=True,sources_unchanged=True),duration_s=.41)
        for fail in (False,True):
            calls=[]
            def probe(path,out,**kw):
                calls.append((kw['case'],kw['tolerance']))
                return dict(completed=not fail,sources_unchanged=True,elapsed_s=0.)
            with tempfile.TemporaryDirectory() as t,patch.object(a.service,'run',return_value=prefix),patch.object(a.probe,'run',side_effect=probe),patch.object(a,'outcomes',return_value={'synthetic':True}),patch.object(a.compare,'run',return_value={'passed':True}):
                result=a.run(Path(t)/'out')
            self.assertEqual(result['passed'],not fail)
            self.assertEqual(len(calls),1 if fail else 8)
            self.assertEqual(calls[0],('combined_loss',1e-7))

    def test_outcomes_do_not_label_holding_as_a_stop(self):
        row=dict(time_s=1.3,payload_down_m=1.1,payload_speed_m_s=.2)
        d=dict(injected=True,fault_join=dict(before=dict(drive=dict(q=[0]*7+[1.],brake_heat=0.))),
            frames=[row],samples=[row],final=dict(drive=dict(v=[0]*7+[.2],circuit=[-40.],brake_heat=1.),modes=[0,0]))
        result=a.outcomes(d)
        self.assertAlmostEqual(result['maximum_downward_displacement_after_fault_m'],.1)
        self.assertEqual(result['final_brake_mode'],0);self.assertFalse(result['hardware_safe'])
        self.assertEqual(result['final_payload_speed_m_s'],.2)


if __name__=='__main__':unittest.main()
