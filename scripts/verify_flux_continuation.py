"""Retained uninterrupted versus source-restored actual-current continuation."""
import argparse,json,hashlib,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import flux_drive_checkpoint as checkpoint


def advance_until(m,y,t,defect,rows,end):
    count=0
    while t<end:
        boundary=min([end,*[r['time'] for r in rows if r['time']>t]])
        dt=min(1e-5,boundary-t)
        y,new_t,defect=checkpoint.advance(m,y,t,defect,rows,dt)
        if new_t<=t:raise RuntimeError('No clock progress')
        t=new_t;count+=1
    return y,t,defect,count


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output directory required')
    m=checkpoint.drive.Model();y=checkpoint.drive.initial(m,speed=0.);energy=checkpoint.drive.evaluate(m,y)[1]['accounted'];rows=[dict(time=0.,duty=.1,connected=True,isolated=False,dump=False),dict(time=.01,duty=0.,connected=False,isolated=True,dump=False)]
    sources={**checkpoint.sources(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    y,t,defect,first_steps=advance_until(m,y,0.,0.,rows,.00999);saved=checkpoint.pack(m,y,t,defect,energy,rows);restored=checkpoint.unpack(checkpoint.contract.canonical(saved))
    direct=advance_until(m,y,t,defect,rows,.02);resumed=advance_until(restored[0],restored[1],restored[2],restored[3],restored[5],.02)
    row=checkpoint.drive.evaluate(m,direct[0],0.,connected=False,isolated=True)[1];energy_error=abs(row['accounted']+direct[2]-energy)
    checks=dict(exact_state=np.array_equal(direct[0],resumed[0]),exact_clock_and_ledger=direct[1:]==resumed[1:],energy_reference=energy==restored[4],energy=energy_error<1e-6,sources_unchanged=sources=={**checkpoint.sources(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    final=checkpoint.pack(m,direct[0],direct[1],direct[2],energy,rows);result=dict(passed=all(checks.values()),checks=checks,energy_error=float(energy_error),first_steps=first_steps,continuation_steps=direct[3],source_manifest=sources,scope='20 ms complete ALE-current checkpoint/continuation across manual isolation; fixed-radius translating component only')
    a.output.mkdir(parents=True);(a.output/'checkpoint.json').write_text(checkpoint.contract.canonical(saved));(a.output/'final.json').write_text(checkpoint.contract.canonical(final));(a.output/'summary.json').write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
