"""Plot saved static witnesses, never synthesise a motion trajectory."""
import argparse,hashlib,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np


def run(folder,output):
    if output.exists():raise ValueError('Fresh plot output required')
    output.mkdir(parents=True)
    paths=[folder/name for name in ('local8-q16.json','local48-q16.json','summary.json')]
    coarse,fine,summary=[json.loads(p.read_text()) for p in paths]
    fig,axes=plt.subplots(1,2,figsize=(11,5),layout='constrained')
    ax=axes[0];g=fine['guides'][0];ax.add_patch(Circle(g['center'][:2],g['radius'],color='#e1e4e8',label='Fixed spherical guide'))
    for row,label,style,color in ((coarse,'8 local cells (coarse)','--','#bd4038'),(fine,'48 local cells','-','#206da5')):
        p=np.asarray(row['points']);ax.plot(p[:,0],p[:,1],style,color=color,label=label,lw=1.6)
        near=p[:,1]<.16;ax.plot(p[near,0],p[near,1],'.',color=color,ms=3)
    ax.plot(0,0,'ks',ms=5);ax.annotate('Fixed outlet',(0,0),xytext=(.0,-.019),ha='center',fontsize=10)
    ax.annotate('To fixed hook\n(straight span omitted)',(.092,.145),xytext=(.017,.147),arrowprops={'arrowstyle':'->'},fontsize=10)
    reaction=np.asarray(fine['guide_reaction_N']);center=np.asarray(g['center'][:2]);end=center+reaction[:2]*.000015
    ax.annotate('',end,center,arrowprops={'arrowstyle':'->','color':'#6655a1','lw':2})
    ax.text(-.012,.107,f'Cable load on guide\n{np.linalg.norm(reaction)/1000:.3f} kN',fontsize=10,color='#55438c')
    ax.set(xlim=(-.027,.125),ylim=(-.026,.174),aspect='equal',xlabel='Assembly-plane x (m)',ylabel='Assembly-plane y (m)',title='Actual solved cable geometry: bend zoom')
    ax.legend(loc='lower right',fontsize=8);ax.grid(alpha=.18)
    labels=[];ratios=[]
    for key,label in (('space-8-16','8 → 16 local cells'),('space-16-32','16 → 32 local cells'),('space-32-48','32 → 48 local cells'),('quadrature-16-32','16 → 32 quadrature points')):
        row=summary['comparisons'][key];labels.append(label)
        ratios.append(max(v['error_N']/v['limit_N'] for v in row['checks'].values()))
    ax=axes[1];yy=np.arange(len(labels));ax.barh(yy,ratios,color=['#bd4038' if x>1 else '#206da5' for x in ratios]);ax.axvline(1,color='#444444',lw=1,linestyle='--')
    for y,value in zip(yy,ratios):ax.text(value+.12,y,f'{value:.3f}×',va='center',fontsize=10)
    ax.set(yticks=yy,yticklabels=labels,xlim=(0,max(ratios)*1.18),xlabel='Worst force-vector discrepancy / allowed error',title='Coarse failures remain visible')
    ax.invert_yaxis();ax.grid(axis='x',alpha=.18)
    fig.suptitle('STATIC DIAGNOSTIC ONLY · Fixed outlet, hook and guide · No rolling motion qualified',fontsize=12)
    fig.savefig(output/'guide-equilibrium.png',dpi=160);fig.savefig(output/'guide-equilibrium.svg');plt.close(fig)
    receipt=dict(inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope='Saved static geometry/load comparisons only; no generated motion')
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args();run(args.input,args.output)
