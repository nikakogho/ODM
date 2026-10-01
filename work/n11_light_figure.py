"""Actual-world projection of the static candidate, not a simulated trajectory."""
import argparse,hashlib,itertools,json
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon
from scripts import artifact_json


def run(source,output):
    if output.exists():raise ValueError('Fresh figure required')
    c=json.loads((source/'input.json').read_bytes());r=json.loads((source/'summary.json').read_bytes());d=json.loads((source/'design.json').read_bytes());beam=json.loads((source/'beam.json').read_bytes())
    up=np.array(c['cable']['direction']);target=np.array([0.,1.,0.]);cross=np.cross(up,target)
    R=Rotation.from_rotvec(cross/np.linalg.norm(cross)*np.arccos(up@target)).as_matrix()
    np.testing.assert_allclose(R@up,target,atol=1e-12)
    signs=np.array(list(itertools.product((-1,1),repeat=3)));fig,axes=plt.subplots(1,2,figsize=(12,7.5),layout='constrained')
    for ax,h,label in zip(axes,(0,2),('World front projection','World side projection')):
        points=[]
        def box(center,dims,rotation,color,alpha):
            vertices=(np.array(center)+(signs*np.array(dims)/2)@np.array(rotation).T)@R.T
            pts=vertices[:,[h,1]];points.extend(pts);hull=ConvexHull(pts)
            ax.add_patch(Polygon(pts[hull.vertices],facecolor=color,edgecolor=color,alpha=alpha,lw=.5))
        for p in c['package']['components']:
            if p['owner']!='equipment' or p['group']=='pneumatic_gas' or p['name'].startswith(('mount_light_','light_')):continue
            box(p['center_m'],p['dimensions_m'],p['rotation'],'#686e76',.13)
        box(c['person']['center_assembly_m'],c['person']['dimensions_m'],np.eye(3),'#d77e30',.32)
        for m in d['frame_members']:
            pts=np.array([m['start_m'],m['end_m']])@R.T;points.extend(pts[:,[h,1]]);ax.plot(pts[:,h],pts[:,1],color='#2676a6',lw=2.4)
        for b in r['branches']:
            pts=np.array([b['anchor'],b['eye']])@R.T;ax.plot(pts[:,h],pts[:,1],color='#248253',lw=1.5)
        pickup=R@np.array(c['outlet_assembly_m']);com=R@np.array(r['route']['relocated_com'])
        pts=np.array(r['route']['arc'])@R.T;ax.plot(pts[:,h],pts[:,1],color='#75499a',lw=2.5)
        ax.plot([pickup[h],pickup[h]],[pickup[1],pickup[1]+.65],color='#75499a',lw=2.5)
        ax.plot([com[h],pickup[h]],[com[1],pickup[1]],':',color='#75499a',lw=1.1)
        ax.plot(com[h],com[1],'+',color='#111111',ms=12,mew=2)
        ax.plot(pickup[h],pickup[1],'*',color='#75499a',ms=12)
        points.extend([[pickup[h],pickup[1]+.65]]);points=np.array(points)
        lo=points.min(axis=0)-.1;hi=points.max(axis=0)+.1
        ax.set(xlabel=('World x (m)' if h==0 else 'World z (m)'),ylabel='Height y (m)',title=label,xlim=(lo[0],hi[0]),ylim=(lo[1],hi[1]))
        ax.set_aspect('equal');ax.grid(alpha=.15)
        ax.annotate('Gravity',xy=(lo[0]+.12,lo[1]+.1),xytext=(lo[0]+.12,lo[1]+.45),arrowprops=dict(arrowstyle='->'),ha='center',fontsize=10)
    equipment=sum(p['mass_kg'] for p in c['package']['components'])
    fig.suptitle(f"Static tilted candidate: {equipment:.1f} kg equipment + 120 kg person\n{r['tilt_from_upright_deg']:.1f} degrees from upright; 40 x 40 x 3 mm support tubes\nFinite tangent used for balance; moving guide, flexible joints and body fit NOT qualified",fontsize=12)
    handles=[Line2D([],[],color='#d77e30',lw=5,label='Rigid person proxy'),Line2D([],[],color='#686e76',lw=5,label='Existing equipment'),
        Line2D([],[],color='#2676a6',lw=3,label='Added support members'),Line2D([],[],color='#248253',lw=2,label='Eight tension-only straps'),
        Line2D([],[],color='#75499a',lw=2,label='Finite arc / outgoing cable'),Line2D([],[],color='#111111',marker='+',ls='',label='Payload centre of mass')]
    fig.legend(handles=handles,loc='outside lower center',ncol=3,fontsize=10)
    output.mkdir(parents=True);fig.savefig(output/'tilted-suspension.png',dpi=150);plt.close(fig)
    (output/'summary.json').write_text(artifact_json.dumps(dict(scope=__doc__,world_from_assembly=R,body_inclination_deg=r['tilt_from_upright_deg'],
        source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source/'input.json',source/'summary.json',source/'design.json',source/'beam.json',Path(__file__))})),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.output)
