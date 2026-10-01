"""Saved coupled-equilibrium projections, not a mission animation or solid CAD."""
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
from work import n11_coupled_static as coupled


def run(source,output):
    if output.exists():raise ValueError('Fresh static figure required')
    c=json.loads((source/'input.json').read_bytes());r=json.loads((source/'summary.json').read_bytes());detail=json.loads(coupled.route.DETAIL.read_bytes())
    s=r['state'];clear=r['clearance'];b=np.array(s['b']);R=Rotation.align_vectors([[0.,1.,0.]],[b])[0].as_matrix()
    np.testing.assert_allclose(R@b,[0,1,0],atol=1e-12)
    E=np.array(detail['swivel']['pivot_assembly_m']);oldpose=coupled.route.swivel.align(E,np.array(detail['rolling_guide']['center_assembly_m']),np.array(detail['guide_rotor']['axis_assembly']),np.array(detail['swivel']['axis_assembly']),np.array(c['cable']['direction']))
    Q=np.array(s['guide_pose']['rotation'])@oldpose['rotation'].T
    signs=np.array(list(itertools.product((-1,1),repeat=3)));fig,axes=plt.subplots(1,2,figsize=(12,7.5),layout='constrained')
    for ax,h,title in zip(axes,(0,2),('Front projection','Side projection')):
        bounds=[]
        def box(center,dims,rot,color,alpha):
            vertices=(np.array(center)+(signs*np.array(dims)/2)@np.array(rot).T)@R.T;pts=vertices[:,[h,1]];bounds.extend(pts)
            ax.add_patch(Polygon(pts[ConvexHull(pts).vertices],facecolor=color,edgecolor=color,alpha=alpha,lw=.5))
        for part in c['package']['components']:
            if part['owner']!='equipment' or part['group']=='pneumatic_gas' or part['name'].startswith(('mount_light_','light_')):continue
            p=np.array(part['center_m']);rot=np.array(part['rotation'])
            if part['name'] in detail['swivel']['components']:p=E+Q@(p-E);rot=Q@rot
            box(p,part['dimensions_m'],rot,'#69717a',.12)
        box(clear['body_center'],c['person']['dimensions_m'],clear['body_rotation'],'#d77e30',.30)
        for curve in clear['curves']:
            points=np.array(curve['points'])@R.T;new='light_frame_' in curve['name'];ax.plot(points[:,h],points[:,1],color='#18676d' if new else '#2676a6',lw=3. if new else 2.);bounds.extend(points[:,[h,1]])
        for anchor,eye in zip(s['anchors'],s['eyes']):
            points=np.array([anchor,eye])@R.T;ax.plot(points[:,h],points[:,1],color='#248253',lw=1.6)
        root=r['roots'][0];p=R@(np.array(r['node_positions'][root])+np.array(s['u']).reshape(-1,6)[root,:3]);ax.plot(p[h],p[1],'*',color='#b32332',ms=15)
        ax.annotate('Core mount\nnot detailed',xy=(p[h],p[1]),xytext=(8,18),textcoords='offset points',fontsize=10,color='#9b1d2b')
        exit=R@np.array(s['exit']);ax.plot([exit[h],exit[h]],[exit[1],exit[1]+.65],color='#75499a',lw=2.);bounds.append([exit[h],exit[1]+.65])
        com=R@np.array(s['com']);ax.plot(com[h],com[1],'+',color='#111111',ms=11,mew=2)
        p=np.array(bounds);lo=p.min(axis=0)-.12;hi=p.max(axis=0)+.12
        ax.set(xlim=(lo[0],hi[0]),ylim=(lo[1],hi[1]),xlabel='World '+('x' if h==0 else 'z')+' (m)',ylabel='Height (m)',title=title)
        ax.set_aspect('equal');ax.grid(alpha=.15)
        ax.annotate('Gravity',xy=(lo[0]+.13,lo[1]+.08),xytext=(lo[0]+.13,lo[1]+.4),arrowprops=dict(arrowstyle='->'),ha='center',fontsize=10)
    fig.suptitle('Connected 50 mm frame / six-branch static candidate\n120 kg person + 73.1 kg equipment inventory; true world orientation\nMember centerlines, deflection not exaggerated. Core mount unresolved; no mission or hardware qualification.',fontsize=12)
    handles=[Line2D([],[],color='#d77e30',lw=5,label='Rigid person proxy'),Line2D([],[],color='#69717a',lw=5,label='Other equipment'),Line2D([],[],color='#18676d',lw=3,label='Replacement frame'),
        Line2D([],[],color='#2676a6',lw=2,label='Outboard supports'),Line2D([],[],color='#248253',lw=2,label='Six tension-only straps'),Line2D([],[],color='#75499a',lw=2,label='Outgoing cable direction'),Line2D([],[],color='#111111',marker='+',ls='',label='Payload centre of mass')]
    fig.legend(handles=handles,loc='outside lower center',ncol=3,fontsize=10)
    output.mkdir(parents=True);fig.savefig(output/'connected-frame.png',dpi=150);plt.close(fig)
    (output/'summary.json').write_text(artifact_json.dumps(dict(scope=__doc__,world_from_assembly=R,
        source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source/'input.json',source/'summary.json',Path(__file__),coupled.route.DETAIL)})),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.output)
