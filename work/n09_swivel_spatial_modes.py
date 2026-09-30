"""Diagnose failed mesh yaw-rate comparison using conservative modes.

No dynamics replacement, discarded modes or changed acceptance threshold.
Question: does the spatial variation already occur in the equilibrium M/K,
or only in nonlinear contact/time integration? Budget 600 seconds.
"""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from scipy.linalg import eigh
from experiments import variational_compiled as compiled
from scripts import artifact_json
from work import n09_swivel_local_candidate as candidate,n09_swivel_mode_participation as modal


def run(folder,output):
    if output.exists():raise ValueError('Fresh diagnosis required')
    output.mkdir();began=time.perf_counter();sources={**candidate.base.probe.initial.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,modal.__file__,candidate.__file__)}}
    inputs={str(folder/(str(n)+'.json')):hashlib.sha256((folder/(str(n)+'.json')).read_bytes()).hexdigest() for n in (16,28,52)}
    result=dict(scope=__doc__,sources=sources,inputs=inputs,passed=False,cases=[],budget_s=600)
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        for n in (16,28,52):
            m,e,s,_=candidate.load(folder,n);mm=m.mechanical;params=compiled.parameters(mm);q=np.array(s.drive.q);v=np.zeros(mm.size)
            indices=np.r_[1,np.arange(7,7+3*mm.cells),mm.size-7,mm.swivel_index];scale=np.ones(len(indices));scale[-1]=1/.03
            M=compiled.mass(params,q)[np.ix_(indices,indices)]*scale[:,None]*scale[None,:];velocity=np.zeros(len(indices));velocity[-1]=1/scale[-1]
            outputs=np.zeros((1,len(indices)));outputs[0,-1]=scale[-1]
            matrices=[];cases=[]
            for h in (1e-7,5e-8):
                K=np.empty_like(M)
                for j,index in enumerate(indices):
                    if time.perf_counter()-began>600:raise RuntimeError('Spatial modal diagnosis budget')
                    forces=[]
                    for sign in (-1,1):
                        z=q.copy();z[index]+=sign*h*scale[j]
                        acc,mass=compiled.evaluate_raw(params,z,v,e(z,v)[0]);forces.append((mass@acc)[indices]*scale)
                    K[:,j]=-(forces[1]-forces[0])/(2*h)
                matrices.append(K);check=modal.partition(K,M,velocity,outputs)
                values,V=eigh((K+K.T)/2,M);omega=np.sqrt(values);alpha=V.T@M@velocity;amplitude=(outputs@V)[0]*alpha;rank=np.argsort(abs(amplitude))[::-1][:10]
                times=np.arange(21)*.001;rate=np.cos(times[:,None]*omega)@amplitude
                cases.append(dict(step=h,verification=check,dominant_yaw_modes=[dict(frequency_Hz=float(omega[i]/(2*np.pi)),rate_amplitude=float(amplitude[i])) for i in rank],time_s=times,yaw_rate_linear=rate))
            frequencies=[np.array(c['verification']['frequencies_Hz']) for c in cases];error=float(max(abs(frequencies[0]-frequencies[1])/np.maximum(1.,frequencies[1])))
            row=dict(cells=n,cases=cases,frequency_derivative_relative_error=error,passed=all(c['verification']['passed'] for c in cases) and error<=.01)
            result['cases'].append(row);(output/(str(n)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8');print(dict(cells=n,passed=row['passed'],dominant=cases[-1]['dominant_yaw_modes'][:3]),flush=True)
        result['linear_yaw_rate_mesh_errors']=[float(max(abs(np.array(a['cases'][-1]['yaw_rate_linear'])-b['cases'][-1]['yaw_rate_linear']))) for a,b in zip(result['cases'],result['cases'][1:])]
        result['passed']=all(c['passed'] for c in result['cases'])
    except Exception as error:result['failure']=repr(error)
    result.update(sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in {**sources,**inputs}.items()),elapsed_s=time.perf_counter()-began,dynamic_spatial_pass=False)
    result['passed'] &= result['sources_unchanged'];(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','inputs','cases')},flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('static',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.static,a.output)['passed'] else 1)
