"""Fixed gates and state-derived plot for the small articulated campaign."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np


def compare(coarse,fine):
    for row in (coarse,fine):
        if not row['completed'] or not row['sources_unchanged']:raise ValueError('Complete source-frozen cases required')
    for key in ('sources','model','receiver','schedule','case','energy_reference'):
        if coarse[key]!=fine[key]:raise ValueError('Matching physical model and sources required')
    if fine['dt']!=coarse['dt']/2:raise ValueError('Exact timestep halving required')
    a=coarse['final_state'];b=fine['final_state']
    if abs(a['hybrid']['drive']['time']-b['hybrid']['drive']['time'])>1e-12:raise ValueError('Matching horizon')
    errors={k:float(np.max(abs(np.array(a['hybrid']['drive'][k])-b['hybrid']['drive'][k]))) for k in ('q','v','circuit')}
    topology=[row['kind'] for row in a['events']]==[row['kind'] for row in b['events']]
    errors['event_time']=max([abs(x['time']-y['time']) for x,y in zip(a['events'],b['events'])],default=0.) if topology else float('inf')
    limits=dict(q=1e-6,v=1e-5,circuit=1e-5,event_time=1e-7)
    return dict(passed=topology and all(errors[k]<bound for k,bound in limits.items()) and max(coarse['max_energy_error'],fine['max_energy_error'])<1e-6,errors=errors,limits=limits,energy_limit=1e-6)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--coarse',type=Path);p.add_argument('--fine',type=Path);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    a.output.mkdir(parents=True)
    if a.coarse is not None or a.fine is not None:
        if a.coarse is None or a.fine is None:p.error('Both comparison paths required')
        result=compare(*[json.loads(path.read_text()) for path in (a.coarse,a.fine)]);(a.output/'summary.json').write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
    paths={k:Path('work')/f'r25-articulated-launch-{k}-v1' for k in ('capture','capture-half','miss','failure','isolation')}
    rows={k:json.loads((v/'summary.json').read_text()) for k,v in paths.items()};result=compare(rows['capture'],rows['capture-half']);checks={}
    for key,expected in (('capture',['capture']),('miss',['miss']),('failure',['capture','receiver_failure']),('isolation',['capture'])):
        row=rows[key];checks[key]=row['completed'] and row['sources_unchanged'] and [x['kind'] for x in row['events']]==expected and row['max_energy_error']<1e-6
    checks['isolation_flag']=rows['isolation']['final_state']['hybrid']['drive']['isolated'] is True
    checks['isolation_changes_current']=abs(rows['capture']['final_state']['hybrid']['drive']['circuit'][0]-rows['isolation']['final_state']['hybrid']['drive']['circuit'][0])>1e-6
    result.update(case_checks=checks,passed=result['passed'] and all(checks.values()),scope='40 ms soft one-cell fixture, no spatial/full-duty qualification')
    (a.output/'summary.json').write_text(json.dumps(result,indent=2));print(result)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from scripts.run_articulated_receiver_campaign import model
    from scripts import body_winding_join as body
    m=model();nc=m.mechanical.mechanical.size;fig=plt.figure(figsize=(12,8),layout='constrained');ax=fig.add_subplot(2,2,1,projection='3d');f=json.loads((paths['capture']/'frames.json').read_text())
    for index,style,label in ((0,'--','Start'),(-1,'-','40 ms')):
        q=np.array(f[index]['q']);points=body.w.kinematics(m.mechanical.mechanical,q[:nc])[3];ax.plot(*points.T,style,label=f'Cable {label}')
        centers=np.array([frame[2] for frame in body.b.frames(m.mechanical.person,q[nc:])]);ax.plot(*centers.T,style+'o',label=f'Body {label}')
        for strap in m.mechanical.straps:
            start,_=body.e.point(m.mechanical.mechanical,q[:nc],body.e.Point('upper',strap.chassis_point));end,_=body.b.point(m.mechanical.person,q[nc:],strap.segment,strap.body_point);line=np.array((start,end));ax.plot(*line.T,style,color='gray',alpha=.7)
    ax.set(xlabel='x (m)',ylabel='y (m)',zlabel='z (m)',title='Actual state geometry (motion is small)');ax.legend(fontsize=8)
    axes=[fig.add_subplot(2,2,k) for k in (2,3,4)]
    for key in ('capture','miss','failure','isolation'):
        frames=json.loads((paths[key]/'frames.json').read_text());t=[1000*x['time'] for x in frames]
        axes[0].plot(t,[x['receiver_load'] for x in frames],label=key)
        axes[1].plot(t,[max(x['strap_loads']) for x in frames],label=key)
        axes[2].plot(t,[x['circuit'][0] for x in frames],label=key)
    for ax,title,ylabel in zip(axes,('Receiver load','Largest straight-strap load','Actual motor current'),('N','N','A')):
        ax.set(xlabel='Time (ms)',ylabel=ylabel,title=title);ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.suptitle('Articulated launch/receiver fixture — synthetic, zero gravity, EA100 N\nNot a full-duty or physically validated design',fontsize=13);fig.savefig(a.output/'campaign.png',dpi=150);plt.close(fig)
    raise SystemExit(0 if result['passed'] else 1)


if __name__=='__main__':main()
