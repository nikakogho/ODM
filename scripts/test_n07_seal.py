import copy,json,tempfile,unittest
from pathlib import Path
from scripts import n07_seal as seal


class Tests(unittest.TestCase):
    def fixture(self):
        return dict(sources={'x':'digest'},mission_config={'x':1},controller={'phase':'hold'},
            launch_state=dict(payload=dict(config={'x':1},runtime=dict(payload=dict(state=dict(drive=dict(q=[0.],v=[0.],circuit=[0.],time=1.),modes=[0,0],projection_work=0.))))))

    def test_continuation_rejects_changed_state_source_and_controller(self):
        with tempfile.TemporaryDirectory() as root:
            left=Path(root)/'left';right=Path(root)/'right';left.mkdir();right.mkdir();a=self.fixture()
            (left/'final-restart.json').write_text(json.dumps(dict(payload=a)))
            for key in ('none','source','controller','physical'):
                b=copy.deepcopy(a)
                if key=='source':b['sources']['x']='new'
                if key=='controller':b['controller']['phase']='lift'
                if key=='physical':seal.physical(b)['drive']['v'][0]=.02
                (right/'final-restart.json').write_text(json.dumps(dict(payload=b)))
                self.assertEqual(seal.continuation(left,right)['passed'],key=='none')

    def test_nonfinite_difference_cannot_pass(self):
        self.assertFalse(seal.difference([float('nan')],[0.],.001)['passed'])


if __name__=='__main__':unittest.main()
