"""Static, physically scaled explanation of a passing saved trace."""
import argparse,hashlib,json,sys
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_initial_state as initial,receiver_design_inputs as inputs,artifact_json


def orientation_change(first,last):
    a=initial.carrier.reference.rotation(np.asarray(first,dtype=float))[0]
    b=initial.carrier.reference.rotation(np.asarray(last,dtype=float))[0]
    delta=a.T@b
    sine=.5*np.linalg.norm([delta[2,1]-delta[1,2],delta[0,2]-delta[2,0],delta[1,0]-delta[0,1]])
    return float(np.degrees(np.arctan2(sine,.5*(np.trace(delta)-1.))))


def series(model,samples):
    if len(samples)<2:raise ValueError('At least two actual observations required')
    times=np.array([s['time'] for s in samples],dtype=float)
    if not np.all(np.isfinite(times)) or times[0]!=0. or np.any(np.diff(times)<=0):raise ValueError('Strictly increasing original clock from zero required')
    y=np.array([s['physical'] for s in samples],dtype=float)
    for state in y:initial.describe(model,state)
    d=model.base.drive_size;heat=np.r_[np.arange(d-9,d),model.size-2,model.size-1]
    return dict(time_ms=times*1000,orientation_change_deg=[orientation_change(y[0,3:6],v) for v in y[:,3:6]],
        person_root_displacement_mm=1000*(y[:,d:d+3]-y[0,d:d+3]),current_A=y[:,d-12],
        physical_heat_increase_J=y[:,heat].sum(axis=1)-y[0,heat].sum())


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('run','design','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    files=[Path(__file__),Path(initial.__file__),Path(inputs.__file__),a.design,*[a.run/name for name in ('summary.json','manifest.json','1e-08.json')]]
    before={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    summary=json.loads((a.run/'summary.json').read_text());manifest=json.loads((a.run/'manifest.json').read_text())
    if summary.get('passed') is not True:raise ValueError('Passing trace required; do not plot partial run as complete')
    model,_=inputs.parse(a.design.read_bytes())
    if artifact_json.normalize(asdict(model))!=manifest['model']:raise ValueError('Exact saved design required')
    data=series(model,json.loads((a.run/'1e-08.json').read_text())['samples'])
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(2,2,figsize=(11,7.6),layout='constrained');t=data['time_ms']
    fig.suptitle(f'Explicit-input simulation: first {t[-1]:g} ms',fontsize=16)
    ax=axes[0,0];ax.plot(t,data['orientation_change_deg'],'o-',color='#2166ac');ax.set_title('Equipment turns relative to its starting pose');ax.set_ylabel('Orientation change (degrees)')
    ax=axes[0,1]
    for i,(label,color) in enumerate(zip(('X (sideways)','Y (vertical)','Z (depth)'),('#2166ac','#b35806','#5b8c45'))):
        ax.plot(t,data['person_root_displacement_mm'][:,i],'o-',label=label,color=color)
    ax.set_title('Person moves through the strap coupling');ax.set_ylabel('Root displacement (mm)');ax.legend(fontsize=9)
    ax=axes[1,0];ax.plot(t,data['current_A'],'o-',color='#5b459b');ax.set_title('Held command, evolving motor current');ax.set_ylabel('Model current (A; signed convention)')
    ax=axes[1,1];ax.plot(t,data['physical_heat_increase_J'],'o-',color='#b35806');ax.set_title('Physical heat accumulates during support');ax.set_ylabel('Heat increase across modeled losses (J)')
    for ax in axes.flat:ax.set_xlabel('Simulation time (ms)');ax.grid(alpha=.2)
    person_mass=sum(s.mass for s in model.base.person.segments);equipment_mass=model.base.drive.mechanical.carrier.dry_mass
    fig.supxlabel(f'{person_mass:g} kg person + assumed {equipment_mass:g} kg equipment. Marks are saved observations; lines only connect them.\nNon-equilibrium transient, not a lift demonstration or hardware validation.',fontsize=10)
    a.output.mkdir(parents=True);fig.savefig(a.output/'trace.png',dpi=160);plt.close(fig)
    report=dict(rendered=True,source_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==v for f,v in before.items()),
        source_manifest=before,observations=len(t),data=data,scope='Static plots of saved physical data; visual QA is separate.')
    (a.output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8')
    if not report['source_unchanged']:raise RuntimeError('Plot sources changed')
