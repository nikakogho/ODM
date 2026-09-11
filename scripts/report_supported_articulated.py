"""Retain and display the full-weight articulated dual equilibrium fixture."""
import argparse,json,sys
from dataclasses import asdict
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import supported_articulated_dual as f


def run(output):
    m,s,reference=f.fixture();q=np.asarray(s.q);v=np.asarray(s.v);n=m.mechanical.cable.size
    acc,_,row=f.d.rhs(m,q,v,np.asarray(s.circuit),(0.,0.),False,False,False)
    locked=f.d.ports.Sticking(m.mechanical.cable,q[:n],v[:n],s.modes)
    reduced,reactions=locked.response(locked.q,locked.v,acc[:n],row['mass'][:n,:n])
    report=dict(reference=reference,model=asdict(m),state=asdict(s),brake_reactions_nm={str(k):float(x) for k,x in reactions.items()},maximum_static_acceleration=float(max(np.max(abs(reduced)),np.max(abs(acc[n:])))),scope='Discrete static equilibrium only; no dynamic stopping margin or hardware selection')
    output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(report,indent=2))
    fig,ax=plt.subplots(figsize=(7,7),layout='constrained');colors=('tab:blue','tab:orange')
    for i,color in enumerate(colors):
        local=m.mechanical.cable.component(i);index=m.mechanical.cable.indices(i);points=f.w.kinematics(local,q[index])[3]
        ax.plot(points[:,0],points[:,1],'-o',color=color,label=f'Line {i+1}: brake reaction {abs(reactions[(i,"brake")]):.2f} N m')
        anchor=m.mechanical.cable_environment.lines[i].springs[0].a.position
        ax.plot([points[-1,0],anchor[0]],[points[-1,1],anchor[1]],color=color,linestyle=':');ax.plot(anchor[0],anchor[1],'s',color=color)
    frames=f.d.body.body.frames(m.mechanical.person,q[n:]);centers=[frame[2] for frame in frames]
    ax.plot([p[0] for p in centers],[p[1] for p in centers],'-o',color='tab:green',label='Articulated person: 80 + 40 kg')
    ax.scatter(q[0],q[1],marker='s',s=80,color='tab:purple',label='Carried chassis: 40 kg')
    for i,strap in enumerate(m.mechanical.straps):
        a=q[:3]+f.w.rotation(q[3:6])[0]@np.asarray(strap.chassis_point)
        b=f.d.body.body.point(m.mechanical.person,q[n:],strap.segment,strap.body_point)[0]
        ax.plot([a[0],b[0]],[a[1],b[1]],color='tab:red',label='Harness straps (assumed offsets)' if i==0 else None)
        ax.plot([q[0],a[0]],[q[1],a[1]],color='gray',linewidth=1)
        ax.plot([centers[0][0],b[0]],[centers[0][1],b[1]],color='gray',linewidth=1)
    ax.set(xlabel='World X (m)',ylabel='World Y (m)',title='Full-weight static reference — assumed geometry, not a build drawing')
    ax.set_xlim(-1.,1.);ax.set_aspect('equal');ax.grid(alpha=.2);ax.legend(loc='upper center',bbox_to_anchor=(.5,-.12),fontsize=9)
    fig.savefig(output/'equilibrium.png',dpi=150);plt.close(fig);print({k:v for k,v in report.items() if k not in ('model','state')})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    run(a.output)
