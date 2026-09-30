"""Prospective gas-only manifold-volume screen after actual inlet rejection.

No new relief response assumption. Constant supported housing and bus only;
this screen selects candidates for the actual common runtime, not safety.
"""
import hashlib,json,time
from pathlib import Path
from dataclasses import asdict,replace
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_caliper_bank as bank,n10_relief_port as relief,variational_restart as restart,artifact_json


def probe(p,gravity,tol):
    y=bank.initial(p,gravity);controls=(bank.supply.gas.Control(),)*p.supply.count;initial=y.copy();rows=[];t=0.;terminal=None
    def event(t,y):return min(bank.pressure_margins(p,y))
    event.terminal=True;event.direction=-1
    for start,end,fault in ((0.,.2,'healthy'),(.2,.3,'open')):
        if terminal:break
        sol=solve_ivp(lambda t,y:bank.evaluate(p,y,controls,50.,gravity,fault)[0],(start,end),y,method='Radau',rtol=tol,atol=tol*1e-3,max_step=.0005,events=event)
        if not sol.success:raise RuntimeError(sol.message)
        rows.extend(sol.y.T);y=sol.y[:,-1];t=float(sol.t[-1]);terminal='pressure' if len(sol.t_events[0]) else None
    return dict(survived=terminal is None,time_s=t,maximum_gauge_Pa=float(p.maximum_gauge_pressure_Pa-min(min(bank.pressure_margins(p,r)) for r in rows)),
        energy_error_J=bank.accounted(p,y,gravity)-bank.accounted(p,initial,gravity),mass_error_kg=bank.mass_accounted(p,y)-bank.mass_accounted(p,initial),
        final=y.tolist(),parameters=asdict(p),tolerance=tol)


def run():
    output=Path('work/n10-relief-volume-screen-v1')
    if output.exists():raise ValueError('Fresh volume screen required')
    output.mkdir();began=time.perf_counter();parent=Path('work/n10-common-relief-fault-v1/nominal-1e-07.json');data=json.loads(parent.read_bytes())
    p=restart.restore(bank.Parameters(),data['model']['caliper_bank']);gravity=np.zeros(p.supply.count)
    manifest={str(Path(f)):hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in (__file__,bank.__file__,bank.supply.__file__,bank.supply.gas.__file__,bank.valves.__file__,relief.__file__)}
    protocol=dict(scope=__doc__,sources=manifest,parent_sha256=hashlib.sha256(parent.read_bytes()).hexdigest(),volumes_m3=[.00005,.0001,.0002,.0004],tolerances=[1e-7,1e-8],budget_s=180,energy_gate_J=1e-5,mass_gate_kg=1e-10,time_gate_s=1e-5)
    (output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8');cases=[]
    for volume in protocol['volumes_m3']:
        if time.perf_counter()-began>180:raise RuntimeError('Screen review budget')
        candidate=replace(p,supply=replace(p.supply,caliper=replace(p.supply.caliper,reservoir_volume=volume)))
        rows=[probe(candidate,gravity,t) for t in protocol['tolerances']]
        checks=dict(outcome=rows[0]['survived']==rows[1]['survived'],time=abs(rows[0]['time_s']-rows[1]['time_s'])<=1e-5,energy=max(abs(r['energy_error_J']) for r in rows)<=1e-5,mass=max(abs(r['mass_error_kg']) for r in rows)<=1e-10)
        row=dict(volume_m3=volume,rows=rows,checks=checks,numerically_valid=all(checks.values()));cases.append(row);print({k:v for k,v in row.items() if k!='rows'},rows[-1]['survived'],rows[-1]['maximum_gauge_Pa'],flush=True)
    result=dict(cases=cases,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in manifest.items()),elapsed_s=time.perf_counter()-began,scope=__doc__)
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')


if __name__=='__main__':run()
