"""Saved physical attachment geometry and loads; no invented body surface."""
import argparse,json,sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import body_winding_join as j,articulated_body as b
from experiments import variational_winding as w,variational_environment as e

p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
raw=json.loads((a.input/'summary.json').read_text());frames=json.loads((a.input/'frames.json').read_text())
def tuples(row):return {k:tuple(v) if isinstance(v,list) else v for k,v in row.items()}
mm=raw['model'];mechanical=w.Model(**tuples(mm['mechanical']));person=b.Model(tuple(b.Segment(**tuples(s)) for s in mm['person']['segments']),tuple(mm['person']['gravity']));m=j.Model(mechanical,person,tuple(j.Strap(**tuples(s)) for s in mm['straps']))
q=np.array(frames[-1]['q']);n=mechanical.size;fig=plt.figure(figsize=(12,5.4));ax=fig.add_subplot(121,projection='3d');loads=fig.add_subplot(122)
cable=w.kinematics(mechanical,q[:n])[3];ax.plot(*cable.T,color='#237a99',label='Cable centreline')
ax.scatter(*q[:3],marker='s',s=55,color='#333333',label='40 kg chassis COM')
bf=b.frames(person,q[n:])
for i,(_,_,center,_) in enumerate(bf):
    ax.scatter(*center,s=45,color='#8051a1');ax.text(*center,f'  Segment {i}: {person.segments[i].mass:g} kg')
    if i:
        joint=b.point(person,q[n:],i,person.segments[i].child_joint)[0];parent=bf[person.segments[i].parent][2]
        ax.plot(*np.array((parent,joint,center)).T,color='#8051a1',lw=2,label='Joint-linked COMs')
for i,s in enumerate(m.straps):
    start=e.point(mechanical,q[:n],e.Point('upper',s.chassis_point))[0];end=b.point(person,q[n:],s.segment,s.body_point)[0]
    ax.plot(*np.array((start,end)).T,color=('#d07a22','#648d32')[i],lw=2,label=f'Strap {i+1}')
ax.set(xlabel='X (m)',ylabel='Y (m)',zlabel='Z (m)',title=f'Saved geometry at {frames[-1]["time"]:.3f} s')
ax.set_box_aspect((1.3,1.3,.6));ax.legend(fontsize=8,loc='upper left');ax.view_init(elev=20,azim=-65)
for i in range(len(m.straps)):loads.plot([f['time'] for f in frames],[f['strap_loads'][i] for f in frames],label=f'Strap {i+1}',color=('#d07a22','#648d32')[i])
loads.set(xlabel='Time (s)',ylabel='Strap tension (N)',title='Actual simulated loads');loads.grid(alpha=.2);loads.legend()
fig.suptitle('Articulated force-transfer fixture — zero gravity, soft cable, no body/contact surface')
fig.tight_layout();a.output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.output,dpi=160);print(a.output)
