import copy,json,subprocess,sys,unittest
from scripts import compiled_continuation as c,motor_hold_reference as fixture


class CompiledContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m,s,d,_=fixture.initial();commands=[dict(time=0.,duty=d,clutch_capacity=1000.,brake_capacity=0.,connected=True,isolated=False,dump=False),dict(time=.0002,duty=0.,clutch_capacity=1000.,brake_capacity=0.,connected=True,isolated=False,dump=False)]
        cls.doc=c.pack(m,s,fixture.h.accounted(m,s),commands);cls.text=json.dumps(cls.doc)

    def test_same_partition_json_restart_exact(self):
        a,_=c.advance(self.text,.0001);b,_=c.advance(c.contract.canonical(a),.0001)
        again,_=c.advance(json.dumps(json.loads(json.dumps(a))),.0001)
        self.assertEqual(b,again);self.assertEqual(c.unpack(json.dumps(b))[2],c.unpack(self.text)[2])

    def test_fresh_process_exact(self):
        expected,_=c.advance(self.text,.0001)
        code='import sys; from scripts import compiled_continuation as c; print(c.advance(sys.stdin.read(),.0001)[0]["sha256"])'
        result=subprocess.run([sys.executable,'-c',code],input=self.text,text=True,capture_output=True,check=True,timeout=90)
        self.assertEqual(result.stdout.strip(),expected['sha256'])

    def test_policy_corruption_rejected(self):
        for field,value in [('backend','original'),('schema','unknown'),('runtime',{}),('sources',{})]:
            doc=copy.deepcopy(self.doc);doc['payload'][field]=value;doc['sha256']=c.contract.digest(doc['payload'])
            with self.assertRaises(ValueError):c.unpack(json.dumps(doc))
        for text in ('{"x":NaN}','{"x":1,"x":2}',json.dumps(self.doc['payload']['physical'])):
            with self.assertRaises(ValueError):c.unpack(text)

    def test_schedule_boundary(self):
        with self.assertRaises(ValueError):c.advance(self.text,.0003)
        for dt in (0.,-1.,float('nan'),True):
            with self.assertRaises(ValueError):c.advance(self.text,dt)


if __name__=='__main__':unittest.main()
