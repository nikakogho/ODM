"""Actual attachment coordinates and saved late-motion speeds for two layouts."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--design',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    files=[a.baseline/'summary.json',a.candidate/'summary.json',a.candidate/'manifest.json',a.design]
    old,new,manifest,design=[json.loads(f.read_text()) for f in files]
    a.output.mkdir(parents=True);fig=plt.figure(figsize=(11,8),layout='constrained');grid=fig.add_gridspec(2,2,height_ratios=(1,1.2))
    for i,(name,straps) in enumerate((('Two-point diagonal',design['person_design']['model']['straps']),('Four-point candidate',manifest['model']['base']['straps']))):
        ax=fig.add_subplot(grid[0,i]);x=np.array([s['chassis_point'] for s in straps])*1000
        ax.scatter(x[:,0],x[:,2],s=100,label='Strap attachment');ax.scatter(0,0,marker='+',s=130,color='black',label='Equipment origin')
        for j,point in enumerate(x):ax.annotate(f'{j+1}',point[[0,2]],xytext=(7,7),textcoords='offset points')
        ax.set(title=name,xlabel='Equipment X (mm)',ylabel='Equipment Z (mm)',xlim=(-160,160),ylim=(-85,85),aspect='equal');ax.grid(alpha=.2);ax.legend(fontsize=8,loc='lower center')
    ax=fig.add_subplot(grid[1,:])
    for data,label,style in ((old,'Two-point baseline','--'),(new,'Four-point candidate','-')):
        rows=[r for r in data['samples'] if r['time']>=.7-1e-12]
        ax.plot([r['time'] for r in rows],[1000*max(r['speeds'].values()) for r in rows],style,label=label)
    ax.axhline(1,color='black',ls=':',label='Sampled quietness threshold');ax.axvspan(1.4,1.5,color='.8',alpha=.3,label='Declared final 100 ms')
    ax.set(xlabel='Global time (s)',ylabel='Largest of four speeds (mm/s)',title='Person, equipment, receiver terminal and reel all included');ax.grid(alpha=.2);ax.legend(ncol=2,fontsize=9)
    fig.suptitle('Harness attachment layout test: same total vertical stiffness and damping')
    fig.get_layout_engine().set(rect=(0,.07,1,.94))
    fig.text(.02,.015,'Top views show model attachment points, not a wearable harness design. Bottom: saved 8-cell simulation states.\nOnly layout changes; connectors remain idealized and massless. One-case comparison is not physical qualification.',fontsize=9)
    target=a.output/'support-layout.png';fig.savefig(target,dpi=150)
    (a.output/'receipt.json').write_text(json.dumps(dict(sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path(__file__),*files]},output=str(target.resolve())),indent=2));print(target.resolve())
