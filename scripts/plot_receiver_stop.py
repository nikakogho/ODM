"""Saved-state finite-receiver stopping figure; no generated trajectories."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    files=[a.input/'summary.json',a.input/'16-1e-08.json'];summary,case=[json.loads(f.read_text()) for f in files]
    rows=case['samples'];y=np.array([case['initial'],*[r['physical'] for r in rows]])
    t=np.r_[0.,[r['time'] for r in rows]];n=36+6*case['cells'];b=3+3*len(case['model']['base']['person']['segments'])
    if len(rows)!=70 or not np.all(np.isfinite(y)):p.error('Complete finite 0.7 second trace required')
    a.output.mkdir(parents=True)
    plt.rcParams.update({'font.size':10,'legend.fontsize':9})
    fig,axes=plt.subplots(3,1,figsize=(10,9),layout='constrained')
    axes[0].plot(t,1000*(y[:,n+1]-y[0,n+1]),label='Person root')
    axes[0].plot(t,1000*(y[:,1]-y[0,1]),label='Carried equipment',ls=':')
    axes[0].plot(t,np.r_[0.,[1000*(r['command']['reference_height']-y[0,n+1]) for r in rows]],label='Requested person rise',ls='--',color='.4')
    axes[0].set(ylabel='Rise (mm)',title='Reaching the height is not the same as stopping');axes[0].legend()
    for indices,label in ((slice(n+b,n+b+3),'Person root'),(slice(9,12),'Equipment'),(slice(21,24),'Receiver terminal')):
        axes[1].plot(t,1000*np.linalg.norm(y[:,indices],axis=1),label=label)
    axes[1].plot(t,1000*abs(y[:,15]),label='Reel payout/retrieval',ls='--')
    axes[1].axhline(1,color='black',ls=':',label='Stop limit: 1 mm/s')
    visible=t>=.5
    maximum=max(np.max(np.linalg.norm(y[visible,sl],axis=1)) for sl in (slice(n+b,n+b+3),slice(9,12),slice(21,24)))
    maximum=max(maximum,float(np.max(abs(y[visible,15]))))
    axes[1].set_ylim(-.5,maximum*1350)
    axes[1].set(xlim=(.5,.7),ylabel='Total speed (mm/s)',title='After the command stops: every load-path component must settle');axes[1].legend(ncol=2)
    axes[2].plot(t,abs(y[:,24+6*case['cells']]),label='Actual motor current')
    axes[2].axhline(100,color='black',ls=':',label='Simulation current limit: 100 A')
    axes[2].set(ylabel='Current magnitude (A)',xlabel='Time (s)',title='Current headroom is limited during acceleration');axes[2].legend()
    for ax in axes:ax.grid(alpha=.2)
    verdict='PASS' if summary['passed'] else 'FAIL'
    fig.suptitle(f'120 kg person + 40 kg equipment; compliant receiver ({verdict})')
    fig.get_layout_engine().set(rect=(0,.045,1,.94))
    fig.text(.02,.01,'Saved 3D model states, joined by straight lines. Assumed compliance and exact-state control; not hardware validation.',fontsize=9)
    target=a.output/'receiver-stop.png';fig.savefig(target,dpi=150)
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path(__file__),*files]}
    (a.output/'receipt.json').write_text(json.dumps(dict(sources=sources,input_passed=summary['passed'],output=str(target.resolve())),indent=2))
    print(target.resolve())
