"""Orthographic material/route views from the fresh loaded equilibrium."""
from pathlib import Path
import argparse,json,itertools,hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Circle
from scipy.spatial import ConvexHull
from scripts import n09_swivel_body as swivel,artifact_json
from work import n09_swivel_loaded_probe as loader


def main():
    p=argparse.ArgumentParser();p.add_argument('--initial',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh source-linked figure required')
    c,m,e,s,fixed=loader.load(args.initial);a=loader.a;mm=m.mechanical;q=np.array(s.drive.q)
    saved=json.loads(args.initial.read_text());origin=np.array(saved['report']['carrier_origin_assembly_m']);P=np.array(saved['report']['carrier_principal_to_assembly'])
    R=a.w.rotation(q[3:6])[0];Q,_=swivel.frame(mm,q);E=q[:3]+R@np.array(mm.swivel_pivot)
    axis=R@np.array(mm.swivel_axis);normal=R@swivel.spin_axis(mm,q);radial=np.cross(normal,axis);basis=np.column_stack((axis,radial,normal))
    def project(points,pair):return ((np.asarray(points)-E)@basis)[:,pair]*1000
    fig,axes=plt.subplots(1,2,figsize=(13,6.7),layout='constrained')
    colors=dict(pivot='#7860a3',yoke='#64748b',brace='#c69a3a',carriage='#929292',guide='#298b70')
    yaw=set(c['swivel']['components']);moving=set(c['traverse']['moving_components']);drawn=[]
    for row in c['package']['components']:
        name=row['name']
        if not (name.startswith('left_pivot_') or name.startswith('left_yoke_') or name.startswith('mount_left_swivel_brace_') or name=='left_carriage'):continue
        local=P.T@(np.array(row['center_m'])-origin);rotation=P.T@np.array(row['rotation'])
        if name in yaw:local,_=swivel.local_point(mm,q,local);rotation=Q@rotation
        elif name in moving:local+=np.array(mm.carriage_slope)*(q[6]-mm.carriage_reference_length)
        center=q[:3]+R@local;rotation=R@rotation;dim=np.array(row['dimensions_m'])
        if row.get('shape')=='uniform_annulus_y':
            angle=np.linspace(0,2*np.pi,73)[:-1];points=[]
            for y in (-dim[1]/2,dim[1]/2):points.extend([center+rotation@np.array([dim[0]/2*np.cos(t),y,dim[2]/2*np.sin(t)]) for t in angle])
        else:points=[center+rotation@(np.array(sign)*dim/2) for sign in itertools.product((-1,1),repeat=3)]
        kind='pivot' if 'pivot_' in name else 'yoke' if 'yoke_' in name else 'brace' if 'brace_' in name else 'carriage'
        for ax,pair in zip(axes,((0,1),(2,1))):
            z=project(points,pair);hull=ConvexHull(z);ax.add_patch(Polygon(z[hull.vertices],facecolor=colors[kind],edgecolor=colors[kind],alpha=.22,lw=.8))
        drawn.append(name)
    center_local,_=swivel.local_point(mm,q,e.guide.center);center=q[:3]+R@center_local
    # Actual sheave profile boundaries, not the legacy mass-box proxy.
    gp=project([center],(0,1))[0];axes[0].add_patch(Circle(gp,e.guide.outer_radius*1000,fill=False,color=colors['guide'],lw=2))
    axes[0].add_patch(Circle(gp,(e.guide.groove_major_radius-e.guide.groove_minor_radius)*1000,fill=False,color=colors['guide'],lw=1,ls='--'))
    z=project([center],(2,1))[0];axes[1].add_patch(Polygon([[z[0]-e.guide.half_width*1000,z[1]-e.guide.outer_radius*1000],[z[0]+e.guide.half_width*1000,z[1]-e.guide.outer_radius*1000],[z[0]+e.guide.half_width*1000,z[1]+e.guide.outer_radius*1000],[z[0]-e.guide.half_width*1000,z[1]+e.guide.outer_radius*1000]],fill=False,color=colors['guide'],lw=2))
    points=a.w.kinematics(mm,q)[3]
    for ax,pair,title in zip(axes,((0,1),(2,1)),('Along the sheave plane','Looking along the swivel axis')):
        rope=project(points,pair);ax.plot(rope[:,0],rope[:,1],color='#ce4a31',lw=2.5,label='Computed rope centreline');ax.scatter([0],[0],marker='+',s=80,color='#222222',label='Swivel axis / rope entry')
        ax.set_aspect('equal');ax.set_title(title);ax.set_xlabel(('Incoming-axis position' if pair[0]==0 else 'Lateral position')+' (mm)');ax.set_ylabel('Radial position (mm)');ax.grid(alpha=.2)
    axes[0].set_xlim(-175,85);axes[0].set_ylim(-85,120);axes[1].set_xlim(-45,145);axes[1].set_ylim(-85,120)
    for kind,label in [('pivot','Pivot / bearing envelopes'),('yoke','Yoke plates'),('brace','Hollow support members'),('guide','Sheave boundary')]:axes[0].plot([],[],color=colors[kind],lw=3,label=label)
    axes[0].legend(loc='upper left',fontsize=8)
    fig.suptitle('Loaded swivel candidate: actual source-bound equilibrium',fontsize=15)
    load=saved['equilibrium']['receiver_N'][1];equipment=saved['report']['total_mass_kg']-c['person']['mass_kg']
    fig.supxlabel(f'{load:,.2f} N receiver load | {equipment:.2f} kg provisional equipment | Joints and keeper unfinished; not a build drawing',fontsize=10)
    args.output.mkdir();fig.savefig(args.output/'assembly.png',dpi=160);plt.close(fig)
    (args.output/'provenance.json').write_text(artifact_json.dumps(dict(input_sha256=hashlib.sha256(args.initial.read_bytes()).hexdigest(),driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),rendered_components=drawn,scope=__doc__,source_contract_checked=True)),encoding='utf-8')


if __name__=='__main__':main()
