import json,subprocess,sys,unittest
import numpy as np
from scripts import ale_port_checkpoint as c
from scripts.test_carrier_current_join import fixture


SETTINGS=dict(duty=.05,caps=[100.,100.],connected=True,isolated=False,dump=False,maximum_step=1e-5,tolerance=1e-9,method='DOP853')


class CheckpointTests(unittest.TestCase):
    def test_runner_compares_canonical_not_container_types(self):
        from scripts.run_ale_port_restart import canonical_digest
        self.assertEqual(canonical_digest({'x':(1.,2.)}),canonical_digest({'x':[1.,2.]}))
        self.assertNotEqual(canonical_digest({'x':(1.,2.)}),canonical_digest({'x':[1.,3.]}))

    def test_exact_roundtrip_and_fresh_process_next_step(self):
        m=fixture();s=c.h.initial(m,speed=0.);doc=c.pack(m,s,settings=SETTINGS);text=c.contract.canonical(doc)
        mm,ss,settings,energy=c.unpack(text);self.assertEqual(mm,m);self.assertEqual(ss,s)
        expected,_=c.advance(text,.00002)
        code='import sys; from scripts import ale_port_checkpoint as c; print(c.contract.canonical(c.advance(sys.stdin.read(),.00002)[0]))'
        result=subprocess.run([sys.executable,'-c',code],input=text,text=True,capture_output=True,check=True)
        self.assertEqual(json.loads(result.stdout),json.loads(c.contract.canonical(expected)))

    def test_rehashed_inconsistent_payload_rejected(self):
        doc=c.pack(fixture(),c.h.initial(fixture(),speed=0.),settings=SETTINGS)
        for mutate in (lambda p:p.update(backend='numba-reel-v1'),lambda p:p['runtime'].update(python='wrong'),lambda p:p['state'].update(time=.1),lambda p:p['model']['gear'].update(output_inertia=.3),lambda p:p['state'].update(projection_work=1.),lambda p:p['settings'].update(method='unknown')):
            bad=json.loads(c.contract.canonical(doc));mutate(bad['payload']);bad['sha256']=c.contract.digest(bad['payload'])
            with self.assertRaises(ValueError):c.unpack(c.contract.canonical(bad))


if __name__=='__main__':unittest.main()
