import copy
import unittest
from scripts import unloading_trace_audit as audit


def fixture():
    y=[0.]*68; y[57]=.002
    parent=dict(samples=[dict(time=1.55,physical=y)],events=[])
    case=dict(initial=y.copy(),events=[dict(kind='command',time=1.55,projection_work=0.,ports=[],before=[0,0],after=[0,0],capacities=[150.,150.])],projection_work=0.,numerical_defect=0.,steps=[])
    for i in range(30):
        case['steps'].append(dict(time=1.55+.005*(i+1),physical=y.copy(),modes=[0,0],current_A=0.,motor_rate_rad_s=0.,person_speed=.002,equipment_speed=0.,projection_work=0.,numerical_defect=0.,energy_error=0.,mesh_torque_Nm=0.,clutch_reaction_Nm=0.,brake_reaction_Nm=0.))
    return case,parent


class Tests(unittest.TestCase):
    def test_low_current_does_not_imply_body_quiet_or_isolation(self):
        c,p=fixture(); result=audit.inspect(c,p,2)
        self.assertFalse(result['body_quiet']); self.assertFalse(result['isolated'])

    def test_corruption_is_rejected(self):
        for key in ('clock','nan','heat','speed','current','mode','initial','missing','events','projection','defect','reaction_nan','event_mode'):
            with self.subTest(key=key):
                c,p=fixture(); r=c['steps'][5]
                if key=='clock':r['time']=0.
                if key=='nan':r['time']=float('nan')
                if key=='heat':r['physical'][-1]=1.
                if key=='speed':r['person_speed']=0.
                if key=='current':r['current_A']=1.
                if key=='mode':r['modes']=[2,0]
                if key=='initial':c['initial'][0]=1.
                if key=='missing':c['steps'].pop()
                if key=='events':c['events']=[]
                if key=='projection':c['projection_work']=float('nan')
                if key=='defect':c['numerical_defect']=1.
                if key=='reaction_nan':r['brake_reaction_Nm']=float('nan')
                if key=='event_mode':c['events'][-1]['after']=[2,0]
                with self.assertRaises(ValueError):audit.inspect(c,p,2)


if __name__=='__main__':unittest.main()
