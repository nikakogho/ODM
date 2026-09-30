import copy,unittest
from scripts import compare_n10_service_cycle as a,test_n10_cycle_compare as fixture


class Tests(unittest.TestCase):
    def pair(self):
        x,y=fixture.Tests().pair()
        for d in (x,y):
            d['model']['caliper_bank']={'supply':{'count':4}}
            for r in d['samples']+d['frames']:
                r.pop('gas');r.pop('valve_fractions')
                r.update(bank=dict(tank_pressure_Pa=1e6,manifold_pressure_Pa=6e5,calipers=[dict(chamber_pressure_Pa=6e5) for _ in range(4)]),bank_state=[0.]*50,bank_controls=[dict(release=True)]*4)
        return x,y

    def test_all_independent_pressure_and_state_channels_compared(self):
        x,y=self.pair();self.assertTrue(a.compare(x,y)['passed'])
        y['samples'][30]['bank_state'][29]=1e-4
        self.assertFalse(a.compare(x,y)['checks']['complete_bank_state'])
        x,y=self.pair();y['samples'][30]['bank']['calipers'][3]['chamber_pressure_Pa']+=51.
        self.assertFalse(a.compare(x,y)['checks']['chamber_pressure_Pa'])
        x,y=self.pair();y['frames'][-1]['bank']['manifold_pressure_Pa']+=51.
        self.assertFalse(a.compare(x,y)['checks']['reservoir_pressure_Pa'])

    def test_changed_commands_nonfinite_and_missing_bank_rejected(self):
        for mutation in ('commands','nonfinite','shape'):
            x,y=self.pair();r=y['samples'][30]
            if mutation=='commands':r['bank_controls'][0]={'release':False}
            elif mutation=='nonfinite':r['bank_state'][0]=float('nan')
            else:r['bank_state'].pop(0)
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):a.compare(x,y)

    def test_wall_energy_and_signed_export_are_compared(self):
        x,y=self.pair()
        for d in (x,y):
            d['model']['caliper_bank']['walls']={'capacity_J_K':[100.,100.],'gas_conductance_W_K':[1.,1.],'ambient_conductance_W_K':[0.,0.]}
            for row in d['samples']+d['frames']:row['bank_state'].extend([0.,0.,0.])
        self.assertTrue(a.compare(x,y)['passed'])
        for index in (-3,-2,-1):
            changed=copy.deepcopy(y);changed['samples'][30]['bank_state'][index]=-.002
            self.assertFalse(a.compare(x,changed)['checks']['complete_bank_state'])

    def test_each_finite_body_store_and_signed_export_are_compared(self):
        x,y=self.pair()
        for d in (x,y):
            d['model']['caliper_bank']['bodies']={'capacity_J_K':[100.]*4,'ambient_conductance_W_K':[0.]*4}
            for row in d['samples']+d['frames']:row['bank_state'].extend([0.]*5)
        self.assertTrue(a.compare(x,y)['passed'])
        for index in range(-5,0):
            changed=copy.deepcopy(y);changed['samples'][30]['bank_state'][index]=-.002
            self.assertFalse(a.compare(x,changed)['checks']['complete_bank_state'])


if __name__=='__main__':unittest.main()
