import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from dataclasses import replace
from scripts import n10_replay_contract as contract, verify_n10_sink_restart as held


class Tests(unittest.TestCase):
    def test_exact_wrapper_extension_missing_changed_duplicate_and_escape(self):
        # Existing source files avoid invented production manifests or write helpers.
        root=Path('.').resolve(); one=Path(contract.__file__).resolve(); two=Path(held.__file__).resolve()
        digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
        required={str(one):digest(one)}; record={**required,str(two):digest(two)}
        self.assertTrue(contract.current_manifest(record,required,root))
        for bad in ({str(two):digest(two)}, {**record,str(one):'0'*64},
                    {**record,str(one.relative_to(root)):digest(one)},
                    {**record,str(root.parent/'outside.py'):'0'*64}):
            with self.assertRaises(ValueError):contract.current_manifest(bad,required,root)

    def test_settings_are_not_silently_defaulted_or_switched(self):
        self.assertEqual(contract.settings({},{}),'finite')
        d=dict(mechanical_jacobian='fixed-bank',inactive_batch_s=.01)
        self.assertEqual(contract.settings(d,d),'fixed-bank')
        for cp in ({},dict(mechanical_jacobian='finite'),dict(mechanical_jacobian='fixed-bank',inactive_batch_s=.05)):
            with self.assertRaises(ValueError):contract.settings(d,cp)

    def test_actual_tail_passes_saved_jacobian_to_integrator(self):
        m,e,s,f,_=held.service.fixture('healthy')
        s=replace(s,drive=replace(s.drive,time=3.99,isolated=True))
        def step(mm,ee,state,dt,**kw):
            self.assertEqual(kw['mechanical_jacobian'],'fixed-bank')
            return replace(state,drive=replace(state.drive,time=state.drive.time+dt)),dict(event=None,energy_error_J=0.)
        with patch.object(held.service.core.stiff,'advance',side_effect=step) as call:
            end,_=held.tail(m,e,s,end_s=4.,fixed=f,tolerance=1e-7,mechanical_jacobian='fixed-bank')
        call.assert_called_once();self.assertEqual(end.drive.time,4.)

    def test_tail_keeps_absolute_sample_boundaries_not_accumulated_steps(self):
        m,e,s,f,_=held.service.fixture('healthy')
        start=16.139999999999997
        s=replace(s,drive=replace(s.drive,time=start,isolated=True)); actual=[]
        def step(mm,ee,state,dt,**kw):
            actual.append(state.drive.time+dt)
            return replace(state,drive=replace(state.drive,time=state.drive.time+dt)),dict(event=None,energy_error_J=0.)
        expected=[];now=start;index=1615
        while now<16.84-1e-12:
            if now>=index*.01-1e-12:index+=1
            now=min(16.84,now+.01,index*.01);expected.append(now)
        with patch.object(held.service.core.stiff,'advance',side_effect=step):
            held.tail(m,e,s,end_s=16.84,fixed=f,tolerance=1e-7,controller_grid=(0.,1615,.01))
        self.assertEqual(actual,expected)
        legacy=[];now=start
        while now<16.84-1e-12:now=min(16.84,now+.01);legacy.append(now)
        self.assertNotEqual(actual,legacy)


if __name__=='__main__':unittest.main()
