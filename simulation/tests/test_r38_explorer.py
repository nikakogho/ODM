from copy import deepcopy
from http.client import HTTPConnection
import json
from pathlib import Path
import tempfile
import threading
import unittest
from simulation.src.odm_sim.r38_explorer import ROOT,Jobs,Server,validate_request

def config():return json.loads((ROOT/'scenarios/e02_supported_reference.json').read_text())

class RequestTests(unittest.TestCase):
    def test_reference_valid(self):self.assertEqual(validate_request(json.dumps(dict(config=config())).encode()),config())
    def test_duplicate_json_rejected(self):
        with self.assertRaises(ValueError):validate_request(b'{"config":{},"config":{}}')
    def test_oversized_unknown_invalid(self):
        for raw in (b' '*65537,b'{"path":"../x"}',b'null'):
            with self.assertRaises(ValueError):validate_request(raw)
    def test_invalid_mass(self):
        c=config();c['person']['mass_kg']=-1
        with self.assertRaises(ValueError):validate_request(json.dumps(dict(config=c)).encode())

class JobTests(unittest.TestCase):
    def test_single_job_snapshot_and_owned_inputs(self):
        release=threading.Event();seen=[]
        def runner(c,path):
            release.wait(5);seen.append(c['person']['mass_kg']);return dict(acceptance=dict(accepted=False),failure='diagnostic')
        with tempfile.TemporaryDirectory() as d:
            jobs=Jobs(d,runner)
            try:
                c=config();key=jobs.submit(c);c['person']['mass_kg']=1
                with self.assertRaises(ValueError):jobs.submit(config())
                view=jobs.get(key);view['status']='fake';self.assertEqual(jobs.get(key)['status'],'running')
                release.set();jobs.close();self.assertEqual(seen,[120.])
                self.assertEqual(jobs.get(key)['status'],'completed');self.assertFalse(jobs.get(key)['acceptance']['accepted'])
            finally:release.set();jobs.close()
    def test_worker_error_retained(self):
        def runner(c,p):raise ValueError('Unsupported fixture')
        with tempfile.TemporaryDirectory() as d:
            jobs=Jobs(d,runner);key=jobs.submit(config());jobs.close()
            self.assertEqual(jobs.get(key)['status'],'failed');self.assertIn('Unsupported fixture',jobs.get(key)['error'])

class HttpTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.jobs=Jobs(self.temp.name,lambda c,p:dict(acceptance=dict(accepted=False),failure='test'))
        self.server=Server(0,jobs=self.jobs);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.temp.cleanup()
    def request(self,method,path,body=None,headers=None):
        c=HTTPConnection('127.0.0.1',self.server.server_port,timeout=5)
        c.request(method,path,body=body,headers=headers or {});r=c.getresponse();status=r.status;data=r.read();c.close();return status,data
    def test_local_config_and_page(self):
        code,data=self.request('GET','/api/config');self.assertEqual(code,200);self.assertIn('token',json.loads(data))
        self.assertEqual(self.request('GET','/')[0],200)
    def test_foreign_host_rejected(self):self.assertEqual(self.request('GET','/api/config',headers={'Host':'attacker.invalid'})[0],403)
    def test_post_requires_token_and_origin(self):
        body=json.dumps(dict(config=config()))
        self.assertEqual(self.request('POST','/api/jobs',body)[0],403)
        self.assertEqual(self.request('POST','/api/jobs',body,{'X-ODM-Token':self.server.token,'Origin':'https://attacker.invalid'})[0],403)
        self.assertEqual(self.request('POST','/api/jobs',body,{'X-ODM-Token':self.server.token})[0],202)
    def test_unserved_paths_and_directory(self):
        for path in ('/src/odm_sim/r38_explorer.py','/scenarios/','/../docs/parts.md','/api/jobs/not-a-job'):
            self.assertEqual(self.request('GET',path)[0],404)

if __name__=='__main__':unittest.main()
