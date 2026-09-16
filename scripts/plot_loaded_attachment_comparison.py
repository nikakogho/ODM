"""Static scientific figure from saved states; no synthetic human animation."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    files=[Path(f'work/r13-rotating-loaded-travel-v1/powered-{n}-0.001.json') for n in (8,16)]
    files.append(Path('work/r13-offset-loaded-window-v1/16-Radau-0.001.json'))
    rows=[json.loads(f.read_text()) for f in files];sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path(__file__),*files]}
    centered=[np.array(row['samples']) for row in rows[:2]];off=np.array(rows[2]['samples'])
    if any(len(x)!=11 for x in centered) or len(off)!=3:raise ValueError('Expected explicit saved sampling grids')
    t=np.arange(11)*10.;ot=np.arange(3)*5.
    plt.rcParams.update({'font.size':10,'axes.titlesize':11,'axes.labelsize':10,'legend.fontsize':9})
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained');blue='#176aa5';orange='#cb5c0d'
    for n,y,style,color in zip((8,16),centered,('--','-'),(orange,blue)):
        axes[0,0].plot(t,(y[:,1]-y[0,1])*1000,style,color=color,label=f'{n} cable cells')
        axes[0,1].plot(t,y[:,24+6*n],style,color=color,label=f'{n} cable cells')
    axes[0,0].set(title='Centered attachment: loaded rise',xlabel='Time (ms)',ylabel='Upward displacement (mm)')
    axes[0,0].annotate('About 0.588 mm after 100 ms',xy=(100,centered[1][-1,1]*1000),xytext=(25,.50),arrowprops={'arrowstyle':'->','color':'0.3'})
    axes[0,1].set(title='Centered attachment: actual motor current',xlabel='Time (ms)',ylabel='Signed motor current (A)')
    for ax in axes[0]:ax.grid(alpha=.2);ax.legend(loc='best')
    ax=axes[1,0];anchor=off[0,18:21];outlet=np.array([.1,.15,.03])
    ax.plot([outlet[0],anchor[0]],[outlet[1],anchor[1]],color=blue,lw=2,label='Initially straight cable')
    ax.scatter([0,outlet[0],anchor[0]],[0,outlet[1],anchor[1]],c=['0.15',orange,blue],s=[45,40,50],marker='o',zorder=4)
    ax.plot([0,outlet[0]],[0,outlet[1]],':',color='0.4')
    ax.annotate('Carrier center\n120 kg person + 40 kg carried',xy=(0,0),xytext=(-.40,.10),arrowprops={'arrowstyle':'-','color':'0.4'})
    ax.annotate('Outlet: 100 mm forward,\n150 mm up, 30 mm sideways',xy=(.1,.15),xytext=(.22,.34),arrowprops={'arrowstyle':'-','color':'0.4'})
    ax.annotate('Ideal fixed anchor',xy=(anchor[0],anchor[1]),xytext=(.21,1.04),arrowprops={'arrowstyle':'-','color':'0.4'})
    ax.annotate('',xy=(.1,.60),xytext=(.1,.20),arrowprops={'arrowstyle':'->','color':orange,'lw':2})
    ax.text(.12,.62,'Cable force direction',fontsize=9)
    ax.annotate('',xy=(0,-.23),xytext=(0,-.03),arrowprops={'arrowstyle':'->','color':'0.25','lw':2})
    ax.text(.04,-.20,'Gravity direction',fontsize=9)
    ax.set(title='Why attachment position matters: initial side view',xlabel='World X (m)',ylabel='World Y (m; up)',xlim=(-.43,.76),ylim=(-.28,1.22));ax.grid(alpha=.15)
    ax.text(-.40,-.26,'Arrows show directions, not force magnitude.',fontsize=8)
    ax=axes[1,1]
    ax.plot(ot,np.degrees(off[:,3]),'o-',color=orange,label='Rotation about X')
    ax.plot(ot,np.degrees(off[:,5]),'s-',color=blue,label='Rotation about Z')
    ax.set(title='Off-center attachment: actual computed rotation',xlabel='Time (ms; shorter window)',ylabel='Rotation-vector components (degrees)')
    ax.grid(alpha=.2);ax.legend(loc='upper left');ax.text(.03,.03,'Markers are saved states; lines only guide the eye.',transform=ax.transAxes,fontsize=8)
    fig.suptitle('Loaded motion and attachment torque — provisional simulation',fontsize=14,y=.985)
    fig.get_layout_engine().set(rect=(0,.08,1,.84))
    fig.text(.02,.018,'Assumed dimensions and lumped carrier; ideal anchor; no resolved harness or finite guide.\nThese saved trajectories do not imply complete spatial, runtime, safety or hardware qualification.',fontsize=9)
    path=a.output/'loaded-attachment-comparison.png';fig.savefig(path,dpi=160)
    report=dict(sources=sources,centered_height_mm=float(centered[1][-1,1]*1000),offset_rotation_degrees=np.degrees(off[-1,3:6]).tolist(),offset_drop_m=float(off[-1,1]),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()),output=str(path.resolve()))
    (a.output/'receipt.json').write_text(json.dumps(report,indent=2));print(report)
