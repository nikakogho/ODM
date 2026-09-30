"""Attribute fine-mesh cost before another trajectory attempt; no qualification."""
import argparse,hashlib,json,time
from pathlib import Path
from dataclasses import replace
import numpy as np
from scripts import artifact_json,n09_routed_checkpoint as legacy
from work import n09_swivel_output_units_probe as base


def run(folder,output):
    if output.exists():raise ValueError('Fresh cost audit required')
    output.mkdir();start=time.perf_counter();results=[]
    for n in (28,52):
        doc=json.loads((folder/(str(n)+'.json')).read_bytes());_,m,e,s,fixed,_=base.probe.initial.seed(contact_cells=doc['contact_cells'],free_cells=doc['free_cells'])
        e=base.a.restart.restore(legacy.native_template(e),doc['environment']);s=base.a.restart.restore(legacy.native_template(s),doc['state']);v=list(s.drive.v);v[m.mechanical.swivel_index]=1.;s=replace(s,drive=replace(s.drive,v=tuple(v)))
        y,rhs,_=base.a.d.interval(m,s.drive,request=0.,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True)
        with base.tangent.installed(m,e,s,fixed) as prepared,base.response.installed():
            cold=time.perf_counter();rhs(y);prepared.evaluate(s.drive,False);cold=time.perf_counter()-cold
            values={}
            for name,fn,count in (('rhs',lambda:rhs(y),20),('jacobian',lambda:prepared.evaluate(s.drive,False),2),('environment',lambda:e(np.array(s.drive.q),np.array(s.drive.v)),20),('metric',lambda:prepared.metric(np.array(s.drive.q)),20)):
                began=time.perf_counter()
                for _ in range(count):fn()
                values[name]=(time.perf_counter()-began)/count
            row=dict(cells=n,cold_s=cold,mean_seconds=values,force_evaluations=prepared.force_evaluations);results.append(row);print(row,flush=True)
    result=dict(scope=__doc__,results=results,elapsed_s=time.perf_counter()-start,inputs={str(folder/(str(n)+'.json')):hashlib.sha256((folder/(str(n)+'.json')).read_bytes()).hexdigest() for n in (28,52)},sources={**base.probe.initial.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.folder,a.output)
