"""Mechanical overload trip timing refinement, without sensor supervision."""
from dataclasses import replace
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.tests.test_r13_limiter_trip import prepared
from simulation.src.odm_sim import r13_drive_world as m


def trial(dt,duty=.3):
    model,s=prepared(.1); model=replace(model,dt=dt)
    initial=m.accounted(model,s); maximum=0.; after=None
    failure=None
    for _ in range(round(.01/dt)):
        try: s=m.step(model,s,m.Command(duty=duty,brake=1.))
        except m.EnergyError as exc:
            failure=str(exc); break
        maximum=max(maximum,abs(m.accounted(model,s)-initial))
        if s.limiter_tripped and after is None: after=s.contact_heat[1]
    return {'dt':dt,'duty':duty,'failure':failure,'last_valid_time':s.electrical.time,'bus':s.electrical.bus,'current':s.electrical.current,'bms_open':s.electrical.bms_open,
            'trip_time':s.limiter_trip_time,'trip_window':s.limiter_trip_window,'tripped':s.limiter_tripped,
            'energy_error':maximum,'limiter_heat':s.contact_heat[1],'heat_after_trip':None if after is None else s.contact_heat[1]-after,
            'rotor_speeds':s.mechanical.rotor_speeds,'configuration':m.mechanical.serialization.digest(m.mechanical.serialization.plain(model))}


if __name__=='__main__':
    out=ROOT/'results/r13c/limiter-trip.json'; rows=[]
    aggressive=trial(2e-5,1.); print(json.dumps({'unprotected_full_PWM':aggressive}),flush=True)
    for dt in (2e-5,1e-5,5e-6):
        row=trial(dt); rows.append(row); print(json.dumps(row),flush=True)
    times=[r['trip_time'] for r in rows]
    gates={'all_trip':all(r['tripped'] and r['failure'] is None for r in rows),'energy':max(r['energy_error'] for r in rows)<1e-5,
           'disconnected_stays_zero_torque':all(r['heat_after_trip']==0 for r in rows),
           'timing_refines':all(t is not None for t in times) and max(times)-min(times)<=4e-5}
    report={'rows':rows,'unprotected_full_PWM':aggressive,'gates':gates,'passed':all(gates.values()),'sources':m.sources()}
    out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8'); print(json.dumps({'passed':report['passed'],'gates':gates}),flush=True)
