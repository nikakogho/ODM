"""Short parameterized implicit continuation and command-boundary campaign."""
import argparse,json,hashlib,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import flux_interval_checkpoint as checkpoint
from scripts.run_supported_flux_reference import fixture


def run(scale,drop,isolate):
    m,s=fixture(4);commands=[dict(time=0.,duty=.1,clutch_capacity=0.,brake_capacity=150.,connected=True,isolated=False,dump=False),dict(time=.001,duty=0. if isolate else .1,clutch_capacity=0.,brake_capacity=100. if drop else 150.,connected=not isolate,isolated=isolate,dump=False)]
    reference=checkpoint.solver.h.accounted(m,s);doc=checkpoint.pack(m,s,reference,commands,tolerance=1e-8 if scale==1 else 1e-10);maximum=0.;rows=[]
    for k in range(int(4/scale)):
        dt=.0005*scale;before=checkpoint.base.base.contract.canonical(doc);doc,report=checkpoint.advance(before,dt);maximum=max(maximum,abs(report['energy_error']));model,state,_,_,_=checkpoint.unpack(checkpoint.base.base.contract.canonical(doc));rows.append(dict(time=state.time,current=state.physical[14+24],payout=state.physical[6]-1.,modes=state.modes,energy_error=checkpoint.solver.h.accounted(model,state)-reference))
    return dict(scale=scale,drop=drop,isolate=isolate,checkpoint=doc,trace=rows,max_interval_energy_error=maximum)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);sources={**checkpoint.sources(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),str(Path('scripts/run_supported_flux_reference.py').resolve()):hashlib.sha256(Path('scripts/run_supported_flux_reference.py').read_bytes()).hexdigest()};rows=[]
    for drop,isolate in ((False,False),(True,True)):
        for scale in (1.,.5):
            row=run(scale,drop,isolate);rows.append(row);(a.output/f'{drop}-{scale}.json').write_text(json.dumps(row,indent=2));print(dict(drop=drop,scale=scale,trace=row['trace']),flush=True)
    errors=[];topology=True
    for x,y in zip(rows[::2],rows[1::2]):
        sx=checkpoint.unpack(checkpoint.base.base.contract.canonical(x['checkpoint']))[1];sy=checkpoint.unpack(checkpoint.base.base.contract.canonical(y['checkpoint']))[1];errors.append(float(np.max(abs(np.asarray(sx.physical)-sy.physical))));topology&=sx.modes==sy.modes and sx.events==sy.events
    checks=dict(state_refinement=max(errors)<1e-6,event_topology=topology,energy=max(abs(t['energy_error']) for row in rows for t in row['trace'])<1e-6,held=all(row['trace'][-1]['payout']==0. for row in rows if not row['drop']),released=all(row['trace'][-1]['payout']>0. for row in rows if row['drop']),isolation_current_decays=all(abs(row['trace'][-1]['current'])<abs(next(t['current'] for t in row['trace'] if t['time']==.001)) for row in rows if row['isolate']),sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()))
    report=dict(passed=all(checks.values()),checks=checks,state_errors=errors,source_manifest=sources,scope='2 ms stiff single translating line, actual current with disconnected clutch, pre-attached receiver; exact command boundaries only, no internal mode-event localization')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2));print(report);raise SystemExit(0 if report['passed'] else 1)
