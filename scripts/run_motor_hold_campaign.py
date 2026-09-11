"""Preloaded, brake-free motor support under provisional parameters."""
import argparse,json,hashlib,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import motor_hold_reference as fixture,flux_continuation_contract as checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);paths=(Path(__file__),Path(fixture.__file__),Path('scripts/run_supported_flux_reference.py'));sources={**checkpoint.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}};rows=[]
    for ratio in (16.,32.):
        for tolerance in (1e-8,1e-10):
            m,s,duty,inputs=fixture.initial(ratio);reference=fixture.h.accounted(m,s);commands=[dict(time=0.,duty=duty,clutch_capacity=1000.,brake_capacity=0.,connected=True,isolated=False,dump=False)];doc=checkpoint.pack(m,s,reference,commands,tolerance=tolerance);result,report=checkpoint.advance(checkpoint.base.base.base.contract.canonical(doc),.001);_,end,_,_,_,_=checkpoint.unpack(checkpoint.base.base.base.contract.canonical(result))
            row=dict(ratio=ratio,tolerance=tolerance,inputs=inputs,checkpoint=result,report=report,body_displacement=float(np.linalg.norm(np.asarray(end.physical[:3])-s.physical[:3])),payout=end.physical[6]-s.physical[6]);rows.append(row);(a.output/f'{ratio}-{tolerance}.json').write_text(json.dumps(row,indent=2));print({k:v for k,v in row.items() if k!='checkpoint'},flush=True)
    differences=[]
    for arow,brow in zip(rows[::2],rows[1::2]):
        astate=checkpoint.unpack(checkpoint.base.base.base.contract.canonical(arow['checkpoint']))[1];bstate=checkpoint.unpack(checkpoint.base.base.base.contract.canonical(brow['checkpoint']))[1];differences.append(float(np.max(abs(np.asarray(astate.physical)-bstate.physical))))
    checks=dict(energy=max(abs(row['report']['energy_error']) for row in rows)<1e-6,refinement=max(differences)<1e-6,short_support=max(row['body_displacement'] for row in rows)<1e-6,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()))
    report=dict(passed=all(checks.values()),checks=checks,state_errors=differences,source_manifest=sources,scope='1 ms preloaded brake-free motor support, not startup, sustained lifting, thermal qualification or a recommendation to hold a person on motor torque')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2));print(report);raise SystemExit(0 if report['passed'] else 1)
