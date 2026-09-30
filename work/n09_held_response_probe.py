"""Independent original-versus-held-response comparison at an actual slack state."""
from pathlib import Path
import argparse,hashlib,time
import numpy as np
from experiments import variational_ports as ports
from scripts import n09_held_response as held,artifact_json
from work import n09_branch_matrix_probe as loader


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh equivalence diagnostic required')
    args.output.mkdir();old,m,e,s,fixed=loader.load(args.input);q=np.asarray(s.drive.q);v=np.asarray(s.drive.v);mm=m.mechanical
    system=ports.Sticking(mm,q,v,brake=True,clutch=False,fixed=fixed);fast=held.Prepared(system);rng=np.random.default_rng(913);rows=[];began=time.perf_counter()
    for i in range(5):
        z=system.q.copy();u=system.v.copy()
        if i:z+=rng.normal(size=len(z))*1e-7;u+=rng.normal(size=len(u))*1e-4
        qq=system.expand(z);vv=system.mapping(z)@u;force=e(qq,vv)[0]
        force[-2]+=.13;force[-1]-=.41
        t=time.perf_counter();original,reaction=system.response(z,u,force,'compiled');old_time=time.perf_counter()-t
        t=time.perf_counter();accelerated,other=fast.response(z,u,force);new_time=time.perf_counter()-t
        absolute=float(max(abs(original-accelerated)));relative=float(np.linalg.norm(original-accelerated)/max(1.,np.linalg.norm(original)));brake=abs(reaction['brake']-other['brake'])
        # Per-channel mixed gate avoids large cable accelerations hiding a
        # wrong body channel; independent scalar torque check is also required.
        passed=bool(np.all(abs(original-accelerated)<=1e-5+1e-8*abs(original))) and brake<1e-7
        rows.append(dict(case=i,maximum_acceleration_difference=absolute,relative_difference=relative,brake_difference_Nm=brake,original_s=old_time,held_s=new_time,passed=passed))
    result=dict(scope=__doc__,rows=rows,passed=all(x['passed'] for x in rows),wall_s=time.perf_counter()-began,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),
        sources={str(Path(x.__file__).name):hashlib.sha256(Path(x.__file__).read_bytes()).hexdigest() for x in (held,ports)},script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)


if __name__=='__main__':main()
