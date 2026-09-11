"""Saved-state geometry and load/current traces for the dual launch fixture."""
import argparse,json,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scripts import twin_winding as twin
from experiments import variational_winding as w,variational_environment as e


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    paths={key:Path('work')/f'r26-dual-launch-{key}-v1' for key in ('capture','miss','weak','isolation')};records={key:json.loads((path/'frames.json').read_text()) for key,path in paths.items()};report=json.loads((paths['capture']/'summary.json').read_text());raw=report['model']['mechanical'];m=twin.Model(w.Model(**{k:tuple(v) if isinstance(v,list) else v for k,v in raw['mechanical'].items()}),tuple(tuple(x) for x in raw['outlets']))
    fig=plt.figure(figsize=(11,8),layout='constrained');geometry=fig.add_subplot(2,2,1,projection='3d');axes=[fig.add_subplot(2,2,i) for i in (2,3,4)]
    for frame,style,label in ((records['capture'][0],'--','start'),(records['capture'][-1],'-','40 ms')):
        q=np.asarray(frame['q'])
        for i in (0,1):
            points=w.kinematics(m.component(i),q[m.indices(i)])[3];geometry.plot(*points.T,style,color=f'C{i}',label=f'Line {i+1}: {label}')
        geometry.scatter(*q[:3],marker='s',color='black');geometry.scatter(*q[6:9],marker='o',color='gray')
        for row in report['model']['environment']['common_springs']:
            if row['a']['body']=='world' or row['b']['body']=='world':continue
            points=np.array([e.point(m.component(0),q[m.indices(0)],e.Point(x['body'],tuple(x['position'])))[0] for x in (row['a'],row['b'])]);geometry.plot(*points.T,style,color='gray',alpha=.6)
    geometry.set(xlabel='x (m)',ylabel='y (m)',zlabel='z (m)',title='Actual cable, COM and strap geometry');geometry.legend(fontsize=8,loc='upper left',bbox_to_anchor=(0.,1.))
    for key,frames in records.items():
        time=np.array([f['time'] for f in frames])*1000;axes[0].plot(time,[f['receiver_loads'][1] for f in frames],label=key);axes[1].plot(time,[f['circuit'][0] for f in frames],label=key);axes[2].plot(time,[f['circuit'][1] for f in frames],label=key)
    for ax,title,unit in zip(axes,('Receiver 2 load','Motor 1 actual current','Motor 2 actual current'),('N','A','A')):ax.set(xlabel='Time (ms)',ylabel=unit,title=title);ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.suptitle('Continuous dual launch: short synthetic fixture, not full-duty validation\n40 kg chassis + 120 kg rigid person; zero gravity; EA = 100 N')
    a.output.mkdir(parents=True);fig.savefig(a.output/'campaign.png',dpi=160);plt.close(fig);files=[p/'frames.json' for p in paths.values()]+[paths['capture']/'summary.json',Path(__file__)];(a.output/'manifest.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2))


if __name__=='__main__':main()
