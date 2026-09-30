"""Orthographic input-geometry comparison; not a rendered physical trajectory."""
import argparse,hashlib,itertools,json
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.lines import Line2D
from scripts import artifact_json


def run(source,output):
    if output.exists():raise ValueError('Fresh figure output required')
    c=json.loads((source/'input.json').read_bytes());r=json.loads((source/'summary.json').read_bytes())
    original=json.loads(Path('work/n10-relocated-mission-input-v1/launch-config.json').read_bytes())['input']
    fig,axes=plt.subplots(1,2,figsize=(11,8),layout='constrained');signs=np.array(list(itertools.product((-1,1),repeat=3)))
    for ax,horizontal,label in zip(axes,(0,2),('Front projection: x','Side projection: z')):
        def box(center,dims,R,color,alpha):
            corners=np.array(center)+(signs*np.array(dims)/2)@np.array(R).T;pts=corners[:,[horizontal,1]]
            hull=ConvexHull(pts);ax.add_patch(Polygon(pts[hull.vertices],facecolor=color,edgecolor=color,alpha=alpha,lw=.6))
        for p in original['package']['components']:
            if p['owner']!='equipment' or p['group']=='pneumatic_gas':continue
            box(p['center_m'],p['dimensions_m'],p['rotation'],'#666d74',.18)
        box(c['person']['center_assembly_m'],c['person']['dimensions_m'],np.eye(3),'#dc7c28',.3)
        for m in r['frame_members']:
            pts=np.array([m['start_m'],m['end_m']]);ax.plot(pts[:,horizontal],pts[:,1],color='#2478a5',lw=2)
        for b in r['branches']:
            pts=np.array([b['anchor'],b['eye']]);ax.plot(pts[:,horizontal],pts[:,1],color='#158056',lw=2.2)
        p=np.array(r['pickup_assembly_m']);old=np.array(original['outlet_assembly_m']);com=np.array(r['payload_com_assembly_m'])
        ax.plot([p[horizontal]]*2,[p[1],1.08],color='#6e4594',lw=2.5)
        ax.plot([p[horizontal]]*2,[com[1],p[1]],':',color='#6e4594',lw=1.1)
        ax.plot(p[horizontal],p[1],'*',color='#6e4594',ms=13);ax.plot(com[horizontal],com[1],'+',color='#111111',ms=11,mew=2)
        ax.plot(old[horizontal],old[1],'x',color='#bd3333',ms=8,mew=2)
        ax.set(xlabel=label+' (m)',ylabel='Vertical y (m)',ylim=(-1.4,1.12));ax.set_xlim((-.5,.5) if horizontal==0 else (-.6,.6))
        ax.set_aspect('equal');ax.grid(alpha=.15)
    fig.suptitle(f"New suspension candidate: {r['model_report']['total_mass_kg']-120:.1f} kg equipment + 120 kg person\nUnchanged body/equipment positions; {r['added_mass_kg']:.2f} kg added frame and pickup allocation\nInput geometry only: actual redirect, joint design and body fit remain unresolved",fontsize=12)
    handles=[Line2D([],[],color='#dc7c28',lw=5,label='Rigid person proxy'),Line2D([],[],color='#666d74',lw=5,label='Existing equipment'),
        Line2D([],[],color='#2478a5',lw=2,label='New frame centre lines'),Line2D([],[],color='#158056',lw=2,label='Eight straps'),
        Line2D([],[],color='#bd3333',marker='x',ls='',label='Old pickup'),Line2D([],[],color='#6e4594',marker='*',ls='',label='New equivalent pickup'),
        Line2D([],[],color='#111111',marker='+',ls='',label='Suspended payload COM')]
    fig.legend(handles=handles,loc='outside lower center',ncol=3,fontsize=9)
    output.mkdir(parents=True);fig.savefig(output/'suspension-geometry.png',dpi=160);plt.close(fig)
    files=(source/'input.json',source/'summary.json',Path('work/n10-relocated-mission-input-v1/launch-config.json'),Path(__file__))
    (output/'summary.json').write_text(artifact_json.dumps(dict(scope=__doc__,source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.output)
