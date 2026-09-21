import unittest
from scripts import finite_handover_trace as audit


def fixture(released):
    y=[0.]*68;t0=1.7;steps=12
    origin=dict(physical=y.copy(),time=t0,numerical_defect=0.,projection_work=0.,events=[],modes=[0,0])
    parent=dict(steps=[dict(origin)],events=[]);rows=[]
    for i in range(steps+1+(21 if released else 0)):
        phase='guard' if i<=steps else ('switch' if i==steps+1 else 'isolated_hold')
        rows.append(dict(physical=y.copy(),time=t0+.001*(i if i<=steps else i-1),phase=phase,modes=[0,0] if phase=='guard' else [2,0],person_speed=0.,equipment_speed=0.,energy_error=0.,numerical_defect=0.,projection_work=0.,translation_quiet=True,mechanical_brake_locked=True,decision=dict(allow_disconnect=released)))
    final={**origin,**{k:rows[-1][k] for k in ('physical','time','modes')}}
    return dict(cells=2,initial=origin,samples=rows,final=final,released=released),parent


class Tests(unittest.TestCase):
    def test_refusal_and_switch_have_distinct_complete_shapes(self):
        for released in (False,True):
            c,p=fixture(released);self.assertEqual(audit.inspect(c,p,12)['disconnected'],released)
    def test_bad_clock_motion_and_ledger_rejected(self):
        for key in ('clock','nan','hidden','heat','mode','ledger','decision','missing','final'):
            with self.subTest(key=key):
                c,p=fixture(True);r=c['samples'][5]
                if key=='clock':r['time']=0.
                if key=='nan':r['energy_error']=float('nan')
                if key=='hidden':r['physical'][57]=.002
                if key=='heat':r['physical'][-1]=1.
                if key=='mode':r['modes']=[2,0]
                if key=='ledger':r['projection_work']=1.
                if key=='decision':c['samples'][12]['decision']['allow_disconnect']=False
                if key=='missing':c['samples'].pop()
                if key=='final':c['final']['time']=0.
                with self.assertRaises(ValueError):audit.inspect(c,p,12)
    def test_switch_cannot_teleport(self):
        c,p=fixture(True);c['samples'][13]['physical'][0]=1.
        with self.assertRaises(ValueError):audit.inspect(c,p,12)


if __name__=='__main__':unittest.main()
