import copy,json,subprocess,sys,unittest
from scripts import sparse_continuation as c,supported_scenario_inputs as inputs

class SparseContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=inputs.example();data['mechanical']['cells']=16;m,s,_=inputs.initial(data)
        commands=[dict(time=0.,duty=0.,clutch_capacity=0.,brake_capacity=150.,connected=True,isolated=False,dump=False),dict(time=.0004,duty=0.,clutch_capacity=0.,brake_capacity=150.,connected=True,isolated=False,dump=False)]
        cls.doc=c.pack(m,s,inputs.h.accounted(m,s),commands);cls.text=json.dumps(cls.doc)

    def test_restart_and_process_exact(self):
        a,_=c.advance(self.text,.0002);text=json.dumps(a);expected,_=c.advance(text,.0002)
        again,_=c.advance(json.dumps(json.loads(text)),.0002);self.assertEqual(expected,again)
        code='import sys; from scripts import sparse_continuation as c; print(c.advance(sys.stdin.read(),.0002)[0]["sha256"])'
        result=subprocess.run([sys.executable,'-c',code],input=text,text=True,capture_output=True,check=True,timeout=90)
        self.assertEqual(result.stdout.strip(),expected['sha256']);self.assertEqual(c.unpack(json.dumps(expected))[2],c.unpack(self.text)[2])

    def test_cross_backend_and_corruption_rejected(self):
        with self.assertRaises(ValueError):c.dense.unpack(self.text)
        for field,value in [('backend','numba-reel-v1'),('schema','compiled-flux-continuation-v1'),('runtime',{}),('sources',{})]:
            doc=copy.deepcopy(self.doc);doc['payload'][field]=value;doc['sha256']=c.contract.digest(doc['payload'])
            with self.assertRaises(ValueError):c.unpack(json.dumps(doc))
        for text in ('{"x":NaN}','{"x":1,"x":2}',json.dumps(self.doc['payload']['physical'])):
            with self.assertRaises(ValueError):c.unpack(text)

    def test_schedule_boundary(self):
        for duration in (.0005,0.,-1.,float('nan'),True):
            with self.assertRaises(ValueError):c.advance(self.text,duration)

if __name__=='__main__':unittest.main()
