from dataclasses import asdict
import copy,unittest
from scripts.n10_absolute_schedule import Schedule
from scripts.n10_service_pressure_window import assess


class Tests(unittest.TestCase):
    def datum(self):
        p=Schedule(motion_duration_s=.01,settle_s=.01)
        samples=[dict(time_s=p.motion_start+k*.01,capacity_Nm=[120.,0.],modes=[0,2],
            bank=dict(manifold_pressure_Pa=730000.,calipers=[dict(chamber_pressure_Pa=700000.,piston_position_m=.001) for _ in range(2)]+[dict(chamber_pressure_Pa=101325.,piston_position_m=-.001)])) for k in range(3)]
        return dict(checks=dict(release=True),profile=asdict(p),samples=samples,model=dict(caliper_bank=dict(active_calipers=[0,1],supply=dict(count=3,caliper=dict(ambient_pressure=101325.)),minimum_release_gauge_pressure_Pa=586054.37,maximum_gauge_pressure_Pa=689475.73)))

    def test_inactive_low_pressure_allowed_but_interior_active_loss_fails(self):
        d=self.datum();self.assertTrue(assess(d)['passed'])
        d['samples'][1]['bank']['calipers'][1]['chamber_pressure_Pa']=680000.
        r=assess(d);self.assertFalse(r['passed']);self.assertFalse(r['checks']['release_pressure'])

    def test_missing_duplicate_mode_clearance_and_nan(self):
        original=self.datum()
        for mutation in ('missing','duplicate','mode','clearance'):
            d=copy.deepcopy(original)
            if mutation=='missing':d['samples'].pop(1)
            if mutation=='duplicate':d['samples'][1]=copy.deepcopy(d['samples'][0])
            if mutation=='mode':d['samples'][1]['modes'][1]=0
            if mutation=='clearance':d['samples'][1]['bank']['calipers'][0]['piston_position_m']=0.
            self.assertFalse(assess(d)['passed'])
        d=self.datum();d['samples'][1]['bank']['calipers'][0]['chamber_pressure_Pa']=float('nan')
        with self.assertRaises(ValueError):assess(d)

    def test_unexercised_is_never_a_pass(self):
        self.assertFalse(assess(dict(checks=dict(release=False)))['passed'])


if __name__=='__main__':unittest.main()
