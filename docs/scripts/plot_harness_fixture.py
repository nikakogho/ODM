"""Render saved geometry and verify the frozen timestep comparison."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from experiments import variational_winding as w,variational_environment as e

p=argparse.ArgumentParser();p.add_argument('coarse',type=Path);p.add_argument('fine',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():p.error('Refusing overwrite')
a.output.mkdir(parents=True)
coarse=json.loads((a.coarse/'frames.json').read_text());fine=json.loads((a.fine/'frames.json').read_text());summary=json.loads((a.coarse/'summary.json').read_text())
if len(coarse)!=len(fine) or max(abs(x['time']-y['time']) for x,y in zip(coarse,fine))>1e-10:raise ValueError('Matching physical observation times required')
qerror=max(float(np.max(abs(np.array(x['q'])-y['q']))) for x,y in zip(coarse,fine));verror=max(float(np.max(abs(np.array(x['v'])-y['v']))) for x,y in zip(coarse,fine))
report=dict(passed=qerror<1e-5 and verror<1e-3,max_coordinate_error=qerror,max_rate_error=verror,coordinate_limit=1e-5,rate_limit=1e-3,scope='generalized coordinates mix m/rad and rates mix m/s and rad/s; both componentwise limits applied')
(a.output/'comparison.json').write_text(json.dumps(report,indent=2));print(report)
m=w.Model(**{k:tuple(v) if isinstance(v,list) else v for k,v in summary['model']['mechanical'].items()})
springs=[e.Spring(e.Point(s['a']['body'],tuple(s['a']['position'])),e.Point(s['b']['body'],tuple(s['b']['position'])),s['rest'],s['stiffness'],s['damping'],s['mode']) for s in summary['environment']['springs']]
fig=plt.figure(figsize=(12,7));fig.suptitle('Independent 40 kg equipment + 120 kg person: free strap fixture',fontsize=15)
for i,index in enumerate((0,-1)):
    ax=fig.add_subplot(2,2,i+1,projection='3d');q=np.array(coarse[index]['q']);positions=[]
    for j,s in enumerate(springs):
        ends=np.array([e.point(m,q,s.a)[0],e.point(m,q,s.b)[0]]);positions.extend(ends)
        ax.plot(*ends.T,color='#64748b');ax.scatter(*ends[0],color='#2563eb',s=22);ax.scatter(*ends[1],color='#ea580c',s=22)
    ax.scatter(*q[:3],color='#2563eb',marker='s',s=65,label='Equipment centre')
    ax.scatter(*q[-8:-5],color='#ea580c',marker='o',s=65,label='Person centre')
    ax.set(xlabel='X (m)',ylabel='Y (m)',zlabel='Z (m)',title=f"Saved state at {coarse[index]['time']:.2f} s",xlim=(-.25,.3),ylim=(-.6,.3),zlim=(-.1,.3));ax.view_init(20,-55)
    if i==0:ax.legend(fontsize=8,loc='upper left')
t=[r['time'] for r in coarse];gap=[np.linalg.norm(np.array(r['q'])[:3]-np.array(r['q'])[-8:-5]) for r in coarse]
ax=fig.add_subplot(2,2,3);ax.plot(t,gap);ax.set(xlabel='Time (s)',ylabel='Centre separation (m)',title='Motion comes from strap forces')
ax=fig.add_subplot(2,2,4);ax.plot(t,[r['heat'] for r in coarse]);ax.set(xlabel='Time (s)',ylabel='Strap heat (J)',title='Passive dissipation, not numerical damping')
fig.text(.5,.015,'No gravity, capture, lift, body surfaces or anatomical pressure in this fixture.',ha='center',fontsize=10)
fig.tight_layout(rect=(0,.04,1,.96));fig.savefig(a.output/'fixture.png',dpi=150)
raise SystemExit(0 if report['passed'] else 1)
