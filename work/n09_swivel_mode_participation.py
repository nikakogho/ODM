"""Conservative local yaw-impulse participation; no physical modes dropped."""
import argparse
from dataclasses import replace,asdict
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from scipy.linalg import eigh
from experiments import variational_compiled as compiled
from scripts import n04_model as a,n09_routed_checkpoint as legacy,artifact_json


def partition(K,M,velocity,outputs,cutoffs=(100.,1000.,10000.)):
    asym=float(np.linalg.norm(K-K.T)/max(1.,np.linalg.norm(K)))
    if asym>1e-6:raise ValueError('Conservative stiffness asymmetry')
    values,V=eigh((K+K.T)/2,M)
    if min(values)<=0:raise ValueError('Positive supported stiffness required')
    omega=np.sqrt(values);alpha=V.T@M@velocity;energies=.5*alpha**2
    physical=.5*velocity@M@velocity
    if physical<=0:raise ValueError('Nonzero declared impulse energy required')
    reconstruction=float(np.max(abs(V@alpha-velocity)))
    energy_error=float(abs(sum(energies)-physical))
    rows=[]
    for cutoff in cutoffs:
        keep=omega/(2*np.pi)>=cutoff
        response=outputs@V
        rows.append(dict(cutoff_Hz=cutoff,mode_count=int(sum(keep)),energy_J=float(sum(energies[keep])),energy_fraction=float(sum(energies[keep])/physical),
            displacement_sum_bound=np.sum(abs(response[:,keep]*alpha[keep]/omega[keep]),axis=1),
            rate_sum_bound=np.sum(abs(response[:,keep]*alpha[keep]),axis=1)))
    return dict(frequencies_Hz=omega/(2*np.pi),modal_energy_J=energies,initial_energy_J=float(physical),bands=rows,
        stiffness_asymmetry=asym,velocity_reconstruction_error=reconstruction,energy_reconstruction_error_J=energy_error,
        passed=reconstruction<=1e-10 and energy_error<=1e-12)


def run(input_path,output):
    if output.exists():raise ValueError('Fresh modal diagnostic required')
    output.mkdir(parents=True);began=time.perf_counter();saved=json.loads(input_path.read_bytes())
    manifest={**a.source_manifest(),str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    result=dict(passed=False,source_manifest=manifest,input_sha256=hashlib.sha256(input_path.read_bytes()).hexdigest(),scope=__doc__)
    try:
        if not saved['completed'] or not saved['sources_unchanged']:raise ValueError('Saved successful static candidate required')
        m,e,s,_=a.build(saved['input'])
        if artifact_json.normalize(asdict(m.mechanical))!=saved['model']['mechanical'] or artifact_json.normalize(asdict(m.electrical))!=saved['model']['electrical']:
            raise ValueError('Original physical parameter values required')
        if any(getattr(m,k) is not None for k in ('drive_loss','mesh_contact','thermal','pneumatic','valves','dump','inverter')):
            raise ValueError('No newly enabled N10 plant features in this static diagnostic')
        receiver=a.e.Spring(a.e.Point('world',(0.,0.,0.)),a.e.Point('hook'),0.,100000.,100.)
        e=replace(e,base=replace(e.base,springs=(*e.base.springs,receiver),dissipation=replace(e.base.dissipation,strain_viscosity=20.)))
        e=a.restart.restore(legacy.native_template(e),saved['environment'])
        mm=m.mechanical;q=np.array(saved['state']['drive']['q']);v=np.zeros(mm.size);params=compiled.parameters(mm)
        indices=np.r_[1,np.arange(7,7+3*mm.cells),mm.size-7,mm.swivel_index]
        scale=np.ones(len(indices));scale[-1]=1/.03
        def force(z):
            if time.perf_counter()-began>300:raise RuntimeError('Modal diagnostic 300 s review budget')
            acc,M=compiled.evaluate_raw(params,z,v,e(z,v)[0]);return (M@acc)[indices]*scale
        residual=float(max(abs(force(q))))
        drive=replace(s.drive,q=tuple(q),v=tuple(v),isolated=True,mode='brake')
        y,rhs,_=a.d.interval(m,drive,environment=e,fixed=tuple(saved['fixed']),isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
        acceleration=float(max(abs(rhs(y)[rhs.coordinate_count:2*rhs.coordinate_count])))
        if residual>.001 or acceleration>1e-4:raise ValueError('Saved pose fails current static balance')
        M=compiled.mass(params,q)[np.ix_(indices,indices)]*scale[:,None]*scale[None,:]
        velocity=np.zeros(len(indices));velocity[-1]=1/scale[-1]
        chosen=[1,mm.size-7,*range(7+3*(mm.cells-1),10+3*(mm.cells-1)),mm.swivel_index]
        outputs=np.zeros((len(chosen),len(indices)))
        for i,index in enumerate(chosen):outputs[i,list(indices).index(index)]=scale[list(indices).index(index)]
        cases=[]
        for h in (1e-7,5e-8):
            K=np.empty_like(M)
            for j,index in enumerate(indices):
                plus=q.copy();minus=q.copy();plus[index]+=h*scale[j];minus[index]-=h*scale[j]
                K[:,j]=-(force(plus)-force(minus))/(2*h)
            cases.append(dict(derivative_step_m_equivalent=h,**partition(K,M,velocity,outputs)))
        freq_error=float(max(abs(np.array(cases[0]['frequencies_Hz'])-cases[1]['frequencies_Hz'])/np.maximum(1.,cases[1]['frequencies_Hz'])))
        result.update(passed=all(c['passed'] for c in cases) and freq_error<=.01,force_residual_N=residual,acceleration_max=acceleration,cases=cases,
            frequency_refinement_relative_error=freq_error,output_names=['carrier_vertical_m','person_vertical_m','receiver_x_m','receiver_y_m','receiver_z_m','yaw_rad'],
            receiver_spring_N_m=100000.,dynamic_qualification=False)
    except Exception as error:result['failure']=repr(error)
    result.update(elapsed_s=time.perf_counter()-began,sources_unchanged=manifest=={**a.source_manifest(),str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    result['passed'] &= result['sources_unchanged'];(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps({k:v for k,v in result.items() if k not in ('source_manifest','cases')}),flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);a0=p.parse_args()
    raise SystemExit(0 if run(a0.input,a0.output)['passed'] else 1)
