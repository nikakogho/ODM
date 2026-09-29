"""Observe, without changing, the failed fine-mesh equilibrium RHS."""
from pathlib import Path
from dataclasses import asdict
import argparse,hashlib,time
import numpy as np
from scripts import n09_direct_initial as initial,artifact_json
from experiments import variational_compiled as compiled


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh diagnostic required')
    args.output.mkdir();original=initial.a.d.interval;records=[];before=initial.sources();began=time.perf_counter()
    def observed(m,s,**kw):
        y,rhs,finish=original(m,s,**kw)
        def recorded(y,*args,**kwargs):
            result=rhs(y,*args,**kwargs);n=rhs.coordinate_count
            locked=initial.a.d.ports.Sticking(m.mechanical,np.asarray(s.q),np.asarray(s.v),clutch=s.mode in ('clutch','both'),brake=s.mode in ('brake','both'),fixed=kw.get('fixed',()))
            acc=locked.mapping(locked.q)@result[n:2*n];M=compiled.mass(compiled.parameters(m.mechanical),np.asarray(s.q))
            largest=np.argsort(abs(acc))[-12:][::-1]
            rows=[dict(index=int(i),cable_node=int((i-7)//3) if 7<=i<7+3*m.mechanical.cells else None,component=int((i-7)%3) if 7<=i<7+3*m.mechanical.cells else None,
                acceleration=float(acc[i]),constrained_force=float((M@acc)[i]),coordinate=float(s.q[i])) for i in largest]
            records.append(dict(model=asdict(m),state=asdict(s),full_acceleration=acc,top=rows));print(rows,flush=True)
            return result
        recorded.coordinate_count=rhs.coordinate_count
        return y,recorded,finish
    initial.a.d.interval=observed
    results=[]
    try:
        for cells in (16,32,48):
            records.clear()
            try:
                c,m,e,s,fixed,report=initial.fixture(cells);r=dict(completed=True,input=c,model=asdict(m),environment=asdict(e),state=asdict(s),report=report)
            except Exception as error:r=dict(completed=False,failure=repr(error))
            r.update(cells=cells,observations=list(records),sources=before,sources_unchanged=before==initial.sources(),instrumentation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
            (args.output/(str(cells)+'.json')).write_text(artifact_json.dumps(r),encoding='utf-8');results.append({k:r.get(k) for k in ('cells','completed','failure')});print(results[-1],flush=True)
    finally:initial.a.d.interval=original
    (args.output/'summary.json').write_text(artifact_json.dumps(dict(cases=results,wall_s=time.perf_counter()-began,sources_unchanged=before==initial.sources(),scope=__doc__)),encoding='utf-8')


if __name__=='__main__':main()
