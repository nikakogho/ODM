"""Plot recorded supported/free package motion, without inventing missing states."""
import argparse,hashlib,itertools,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from work import n10_mission_body_review as body
from scripts import artifact_json


def box(ax,center,R,half,color,alpha):
    signs=np.array(list(itertools.product((-1,1),repeat=3)))
    corners=center+(signs*half)@R.T
    faces=[]
    for axis in range(3):
        for sign in (-1,1):
            indices=np.flatnonzero(signs[:,axis]==sign)[[0,1,3,2]]
            faces.append(corners[indices])
    ax.add_collection3d(Poly3DCollection(faces,facecolor=color,edgecolor=color,linewidth=.25,alpha=alpha))


def pose(ax,c,prepared,row,title):
    m,q0,P,B0,offset,parts=prepared;n=m.mechanical.size;q=np.array(row['q'])
    R=body.a.w.rotation(q[3:6])[0];B=body.a.w.rotation(q[n-5:n-2])[0]
    human=q[n-8:n-5]+B@offset
    for name,local,rotation,half in parts:
        box(ax,q[:3]+R@local,R@rotation,half,'#2478a5' if name=='battery' else '#666d74',.7 if name=='battery' else .16)
    box(ax,human,B@B0.T,np.array(c['person']['dimensions_m'])/2,'#dc7c28',.3)
    for s in row.get('straps',[]):
        points=np.array([s['end_a_m'],s['end_b_m']]);ax.plot(*points.T,color='#1f805b',lw=1)
    points=body.a.w.kinematics(m.mechanical,q)[3];ax.plot(*points.T,color='#232a35',lw=1.5)
    center=(np.array(c['person']['center_assembly_m'])+q0[:3])/2;span=np.array([1.05,1.5,1.05])
    ax.set_xlim(center[0]-span[0],center[0]+span[0])
    # World vertical is y. Swap to Matplotlib's vertical z by rotating the view
    # instead of silently changing coordinates/labels or plotted positions.
    ax.set_ylim(center[1]-span[1],center[1]+span[1]);ax.set_zlim(center[2]-span[2],center[2]+span[2])
    ax.view_init(elev=15,azim=-60,vertical_axis='y');ax.set_box_aspect(2*span)
    ax.set_xlabel('x (m)');ax.set_ylabel('vertical y (m)');ax.set_zlabel('z (m)')
    ax.xaxis.set_major_locator(MaxNLocator(4));ax.yaxis.set_major_locator(MaxNLocator(5));ax.zaxis.set_major_locator(MaxNLocator(4))
    ax.set_title(title,fontsize=11)


def run(supported,free,output):
    if output.exists():raise ValueError('Fresh plot directory required')
    files=[Path(__file__),Path(body.__file__)]
    datasets=[]
    for path in (supported,free):
        paths=[path/(n+'.json') for n in ('config','summary','frames')];files+=paths
        config,summary,frames=[json.loads(p.read_bytes()) for p in paths]
        c=config['launch']['input'];prepared=body.geometry(c)
        metrics=[body.frame(c,prepared,row) for row in frames]
        datasets.append((c,summary,frames,prepared,metrics))
    before={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    fig=plt.figure(figsize=(14,9),layout='constrained');gs=fig.add_gridspec(2,3,height_ratios=(1.5,1))
    for i,(c,summary,frames,prepared,metrics) in enumerate(datasets):
        first=next((j for j,r in enumerate(metrics) if r['overlaps']),None)
        row=frames[-1] if first is None else frames[first];ax=fig.add_subplot(gs[0,i],projection='3d')
        title=('Supported: completed hold' if i==0 else 'Free: first proxy intersection')+f"\n{row['time']:.2f} s"
        pose(ax,c,prepared,row,title)
    c,summary,frames,prepared,metrics=datasets[1]
    released=next((j for j,r in enumerate(frames) if r.get('fixed_coordinates')==[]),None)
    index=0 if released is None else max(0,released-1)
    pose(fig.add_subplot(gs[0,2],projection='3d'),c,prepared,frames[index],
         f"At guide release\n{frames[index]['time']:.2f} s" if released is not None else 'Initial pose; no guide release reached')
    axes=[fig.add_subplot(gs[1,i]) for i in range(3)]
    for i,(_,summary,frames,_,metrics) in enumerate(datasets):
        first=next((j for j,r in enumerate(metrics) if r['overlaps']),None)
        if first is not None:frames=frames[:first+1];metrics=metrics[:first+1]
        t=[r['time'] for r in frames];label='Supported' if i==0 else 'Free after transfer';style='-' if i==0 else '--'
        axes[0].plot(t,[r['person_travel_m'] for r in frames],style,label=label)
        axes[1].plot(t,[r['carrier_rotation_change_deg'] for r in metrics],style,label=label)
        axes[2].plot(t,[r['maximum_strap_N'] for r in metrics],style,label=label)
        if i==1 and released is not None:
            for ax in axes:ax.axvline(t[released],color='.5',lw=.8,ls=':')
    for ax,y in zip(axes,('Person rise (m)','Equipment rotation from initial (deg)','Largest recorded strap force (N)')):
        ax.set_xlabel('Recorded time (s)');ax.set_ylabel(y);ax.grid(alpha=.18);ax.legend(fontsize=8)
    axes[0].axhline(.5,color='.5',ls=':',lw=.8)
    fig.suptitle('Same 120 kg person + 66.743 kg listed package: supported vs free motion',fontsize=15)
    first_hit=next((r['time_s'] for r in datasets[1][4] if r['overlaps']),None)
    limit_text='No recorded proxy intersection.' if first_hit is None else f'Free trace stops at first intersection ({first_hit:.2f} s): no collision response is modeled.'
    fig.supxlabel('Orange: rigid person proxy. Blue: battery. Green: two straps. Grey: equipment.\n'+limit_text+' One-cell cable; ideal actuators.',fontsize=10)
    output.mkdir(parents=True);fig.savefig(output/'mission-comparison.png',dpi=150);plt.close(fig)
    result=dict(scope=__doc__,source_manifest=before,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in before.items()),
        mission_passes=[d[1]['passed'] for d in datasets],free_release_recorded=released is not None,
        terminal_times_s=[d[2][-1]['time'] for d in datasets],hardware_qualified=False)
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--supported',type=Path,required=True);p.add_argument('--free',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.supported,a.free,a.output)
