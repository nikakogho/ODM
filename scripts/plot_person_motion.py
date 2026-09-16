"""Scientific figure from a completed person tracking campaign; no fake motion."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import supported_carrier_person as fixture


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    files=[a.input/'summary.json',a.input/'16-1e-07.json'];summary,data=[json.loads(f.read_text()) for f in files]
    rows=data['rows'];m,_,_,_=fixture.initial(16);y=np.array(data['samples'][0]);n=m.drive_size
    if len(rows)+1!=len(data['samples']) or not rows:p.error('Complete sample grid required')
    a.output.mkdir(parents=True)
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path(__file__),*files,Path(fixture.__file__),Path(fixture.join.legacy.b.__file__)]}
    plt.rcParams.update({'font.size':10,'axes.titlesize':11,'legend.fontsize':9})
    fig=plt.figure(figsize=(12,8),layout='constrained');grid=fig.add_gridspec(2,2)
    ax=fig.add_subplot(grid[0,0])
    # Front projection of actual 3D points, not a fake perspective rendering.
    def line(a,b,**kwargs):ax.plot([a[0],b[0]],[a[1],b[1]],**kwargs)
    origin=y[:3];anchor=y[18:21];line(origin,anchor,color='#166da4',label='Cable to ideal fixed anchor')
    ax.scatter(*anchor[:2],marker='^',s=65,color='#166da4')
    ax.scatter(*origin[:2],marker='s',s=85,color='0.25')
    body_q=y[n:n+m.person.size];frames=fixture.join.legacy.b.frames(m.person,body_q)
    for i,(segment,frame) in enumerate(zip(m.person.segments,frames)):
        center=frame[2];ax.scatter(*center[:2],s=65,color='#8e52a2')
        ax.annotate(f'Body segment {i+1}: {segment.mass:g} kg',xy=center[:2],xytext=(.20,center[1]),arrowprops={'arrowstyle':'-','color':'.5'},fontsize=9)
        if i:line(frames[segment.parent][2],center,color='#8e52a2',lw=3)
    for i,s in enumerate(m.straps):
        point,_=fixture.join.legacy.b.point(m.person,body_q,s.segment,s.body_point)
        line(origin+np.array(s.chassis_point),point,color='#c56d19',lw=2,label='Compliant straps' if i==0 else None)
        line(origin,origin+np.array(s.chassis_point),color='.4',lw=1)
        line(frames[s.segment][2],point,color='.4',lw=1)
    ax.annotate('Ideal fixed anchor',xy=anchor[:2],xytext=(.20,anchor[1]-.1),arrowprops={'arrowstyle':'-','color':'.5'},fontsize=9)
    ax.annotate('Equipment: 40 kg',xy=origin[:2],xytext=(.20,.05),arrowprops={'arrowstyle':'-','color':'.5'},fontsize=9)
    ax.annotate('Two compliant straps',xy=(-.12,-.2),xytext=(-.55,.4),arrowprops={'arrowstyle':'->','color':'.5'},fontsize=9)
    ax.text(-.55,-1.10,'Strap Z positions: +50 / −50 mm\nGray links: rigid attachment offsets',fontsize=8)
    ax.set(title='Initial geometry: front projection of 3D points',xlabel='World X (m)',ylabel='World Y (m; up)',xlim=(-.6,.9),ylim=(-1.2,1.2));ax.grid(alpha=.15)
    t=np.r_[0.,[r['time'] for r in rows]]
    rise=np.r_[0.,[r['person_rise']*1000 for r in rows]];equipment=np.r_[0.,[r['carrier_height']*1000 for r in rows]]
    reference=np.r_[0.,[(r['command']['reference_height']-y[n+1])*1000 for r in rows]]
    ax=fig.add_subplot(grid[0,1]);ax.plot(t,reference,'--',color='0.4',label='Commanded person rise');ax.plot(t,rise,color='#8e52a2',label='Person root');ax.plot(t,equipment,color='0.2',label='Equipment')
    ax.set(title='Actual rise: separate equipment and person',xlabel='Time (s)',ylabel='Upward displacement (mm)');ax.legend();ax.grid(alpha=.2)
    ax=fig.add_subplot(grid[1,0])
    for key,label,color in [('person_speed','Person root','#8e52a2'),('carrier_speed','Equipment','0.2'),('payout_speed','Reel retrieval (−payout)','#166da4')]:
        ax.plot(t,np.r_[0.,[r[key]*1000*(-1 if key=='payout_speed' else 1) for r in rows]],label=label,color=color)
    ax.axhspan(-1,1,color='0.8',alpha=.4,label='±1 mm/s final stop criterion')
    ax.set(title='Actual speeds — stopping is not assumed',xlabel='Time (s)',ylabel='Upward / retrieval speed (mm/s)');ax.legend();ax.grid(alpha=.2)
    ax=fig.add_subplot(grid[1,1]);loads=np.array([data['initial_info']['strap_loads'],*[r['strap_loads'] for r in rows]])
    for i in range(loads.shape[1]):ax.plot(t,loads[:,i],'-' if i==0 else '--',label=f'Strap {i+1}')
    ax.set(title='Actual load sharing between the straps',xlabel='Time (s)',ylabel='Force per strap (N)');ax.legend();ax.grid(alpha=.2)
    verdict='PASS' if summary['passed'] else 'FAIL'
    fig.suptitle(f'Equipment + 120 kg articulated person: {data["duration"]:g} s campaign ({verdict})',fontsize=14)
    fig.get_layout_engine().set(rect=(0,.07,1,.9))
    fig.text(.02,.015,'Assumed geometry/inertia/compliance; ideal anchor; exact-state control. Points and rods are model geometry, not anatomy.\nSaved states only; connecting lines interpolate for reading. No brake handover, sensor faults or human-use qualification.',fontsize=9)
    path=a.output/'person-motion.png';fig.savefig(path,dpi=160)
    (a.output/'receipt.json').write_text(json.dumps(dict(sources=sources,input_passed=summary['passed'],stopping_assessed=summary['stopping_assessed'],
        sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()),output=str(path.resolve())),indent=2))
    print(path.resolve())
