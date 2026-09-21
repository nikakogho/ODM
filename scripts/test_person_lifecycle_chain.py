import copy,json,unittest
from pathlib import Path
from scripts import person_lifecycle_chain as chain


def fixture():
    return [json.loads((Path('work')/name/'16-1e-08.json').read_text()) for name in ('r24-person-controlled-stop-v1','r06-person-stopped-brake-ramp-v1','r06-person-braked-unload-v1','r06-person-isolated-hold-v1')]


class ChainTests(unittest.TestCase):
    def test_real_saved_chain(self):self.assertTrue(chain.audit(*fixture())['passed'])

    def test_boundary_reset_and_clock_corruption_rejected(self):
        for kind in ('state','clock','events'):
            cases=fixture()
            if kind=='state':cases[1]['initial'][0]+=1e-9
            elif kind=='clock':cases[2]['time']+=.001
            else:cases[3]['events'][0]['time']+=.001
            with self.assertRaises(ValueError):chain.audit(*cases)

    def test_internal_heat_reset_rejected(self):
        cases=fixture();cases[1]['steps'][3]['physical'][-1]=0.
        with self.assertRaises(ValueError):chain.audit(*cases)


if __name__=='__main__':unittest.main()
