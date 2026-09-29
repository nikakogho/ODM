import copy,json,unittest
from scripts import n09_state_comparison as c


class Tests(unittest.TestCase):
    def fixture(self):
        return dict(modes=(0,0),events=(),projection_work=.5,drive=dict(q=(1.,2.),v=(0.,0.),circuit=(0.,50.,50.),time=.1,
            brake_heat=.1,clutch_heat=.2,environment_heat=.3,mode='both',isolated=True,bms_open=False))

    def test_json_container_types_do_not_change_physical_state(self):
        x=self.fixture();self.assertTrue(c.compare(x,json.loads(json.dumps(x)))['passed'])

    def test_changed_discrete_state_is_not_hidden_by_normalization(self):
        x=self.fixture();y=copy.deepcopy(x);y['modes']=(0,1)
        self.assertFalse(c.compare(x,y)['passed'])
        y=copy.deepcopy(x);y['drive']['v']=(0.,.01);self.assertFalse(c.compare(x,y)['passed'])
        y=copy.deepcopy(x);y['drive']['q']=(1.,)
        with self.assertRaises(ValueError):c.compare(x,y)


if __name__=='__main__':unittest.main()
