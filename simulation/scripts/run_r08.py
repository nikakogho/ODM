"""Circuit fault and switching-resolution campaign, including failed voltage cases."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r08_circuit as m


def run(c,initial,steps,dt,duty,**switches):
    s=initial; peak=s.bus; residual=0.; error=None; trace=[]
    for tick in range(steps):
        if tick%10==0: trace.append([s.time,s.bus,s.omega,s.current])
        try: new=m.step(c,s,duty,0,dt,**switches)
        except m.EnergyError as exc: error=str(exc); break
        s=new; peak=max(peak,s.bus); residual=max(residual,abs(m.accounted(c,s)-m.accounted(c,initial)))
    trace.append([s.time,s.bus,s.omega,s.current])
    return {'time':s.time,'bus':s.bus,'peak_bus':peak,'omega':s.omega,'current':s.current,'trace':trace,
            'energy_residual':residual,'bms_open':s.bms_open,'dump_heat':s.dump_heat,'error':error}


def main():
    out=ROOT/'results/r08'; out.mkdir(parents=True,exist_ok=True)
    c=m.Circuit(); rows={}
    rows['motoring']=run(c,m.State(),1000,.0001,.2)
    rows['command_loss_freewheel']=run(c,m.State(omega=300),1000,.0001,0,contactor=False)
    rows['control_power_loss_diodes']=run(c,m.State(omega=1000),1000,.0001,0,contactor=False,control_power=False)
    rows['bms_open_dump']=run(c,m.State(bus=60),1000,.0001,0)
    rows['insufficient_dump_overvoltage']=run(replace(c,dump_voltage=79,dump_resistance=1000),m.State(omega=2000),1000,.0001,0,contactor=False,control_power=False)
    refinement=[run(c,m.State(),n,.02/n,.2) for n in (200,400,800,3200)]
    errors=[abs(r['omega']-refinement[-1]['omega']) for r in refinement[:-1]]
    gates={'accounting':all(r['energy_residual']<1e-5 for r in rows.values()),
           'expected_successes':all(rows[k]['error'] is None for k in rows if k!='insufficient_dump_overvoltage'),
           'overvoltage_not_hidden':rows['insufficient_dump_overvoltage']['error'] is not None and 'voltage limit' in rows['insufficient_dump_overvoltage']['error'],
           'bms_physically_isolates':rows['bms_open_dump']['bms_open'] and rows['bms_open_dump']['dump_heat']>0,
           'implicit_midpoint_refinement':all(b<a*.3 for a,b in zip(errors,errors[1:]))}
    report={'checkpoint':'R08','passed':all(gates.values()),'gates':gates,'faults':rows,'refinement':refinement,'errors':errors,
            'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),ROOT/'src/odm_sim/r08_circuit.py')}}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'errors':errors}))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
