"""Orthographic projections of saved candidate geometry, not a motion replay."""
from pathlib import Path
import argparse,json,hashlib,itertools
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.lines import Line2D
from scipy.spatial import ConvexHull


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--candidate-json',type=Path);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh figure required')
    paths=[Path('work/n11-mount-frame-screen-v2/summary.json'),Path('work/n11-strap-route-candidates-v2/input-y0.22-z0.16.json'),Path('work/n11-strap-route-candidates-v2/statics-y0.22-z0.16.json')]
    if args.candidate_json:
        paths=[args.candidate_json];candidate=json.loads(args.candidate_json.read_text());frame,config,statics=[candidate[k] for k in ('frame','input','statics')]
    else:
        frame,config,statics=[json.loads(x.read_text()) for x in paths];frame=frame['candidates']['0.02']
    fig,axes=plt.subplots(1,2,figsize=(12,7),sharey=True)
    colors=dict(body='#d7e5ef',equipment='#71808d',frame='#087f5b',strap='#c4580c')
    def corners(center,dimensions,rotation):return np.array(center)+np.array(list(itertools.product((-1,1),repeat=3)))*np.array(dimensions)/2@np.asarray(rotation).T
    for ax,dims,title,label in zip(axes,[(0,1),(2,1)],['Front projection','Side projection'],['Lateral x (m)','Fore/aft z (m)']):
        body=corners(config['person']['center_assembly_m'],config['person']['dimensions_m'],np.eye(3))[:,dims];h=ConvexHull(body)
        ax.add_patch(Polygon(body[h.vertices],facecolor=colors['body'],edgecolor='#4c657a',linewidth=1))
        for part in config['package']['components']:
            if part['owner']!='equipment':continue
            xy=corners(part['center_m'],part['dimensions_m'],part['rotation'])[:,dims];h=ConvexHull(xy)
            ax.add_patch(Polygon(xy[h.vertices],facecolor='none',edgecolor=colors['equipment'],linewidth=.7,alpha=.55))
        for member in frame['members']:
            xy=np.array([member['start_m'],member['end_m']])[:,dims];ax.plot(*xy.T,color=colors['frame'],linewidth=2)
        for row in statics['branches']:
            xy=np.array([row['anchor'],row['eye']])[:,dims];ax.plot(*xy.T,color=colors['strap'],linestyle='--',linewidth=1.5)
        interfaces=[name for name in frame['nodes'] if name.endswith('frame_interface')];points=np.array([frame['nodes'][name] for name in interfaces])[:,dims]
        ax.scatter(*points.T,marker='s',s=40,c='#111111',zorder=5)
        ax.set_aspect('equal');ax.autoscale_view();ax.margins(.08);ax.set_xlabel(label);ax.set_title(title);ax.grid(alpha=.15)
    axes[0].set_ylabel('Vertical y (m)')
    fig.suptitle('Conditional mounting geometry: body, equipment, straps and added frame',fontsize=14)
    fig.legend(handles=[Line2D([],[],color='#4c657a',lw=8,label='Body box'),Line2D([],[],color=colors['equipment'],lw=1,label='Equipment envelopes'),
                        Line2D([],[],color=colors['frame'],lw=2,label='Added members'),Line2D([],[],color=colors['strap'],ls='--',label='Ideal straps'),
                        Line2D([],[],color='black',marker='s',ls='',label='Assumed fixed interfaces')],loc='lower center',ncol=3,bbox_to_anchor=(.5,.05),frameon=False)
    fig.text(.5,.015,'Saved nominal geometry only. Joints, body contact, full-frame compliance and free suspension are not qualified.',ha='center',fontsize=10)
    fig.tight_layout(rect=(0,.14,1,.95));args.output.mkdir();fig.savefig(args.output/'mount.png',dpi=170);fig.savefig(args.output/'mount.svg')
    (args.output/'provenance.json').write_text(json.dumps(dict(inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope=__doc__),indent=2),encoding='utf-8')


if __name__=='__main__':main()
