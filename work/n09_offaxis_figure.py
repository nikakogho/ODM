"""Saved-state guide contact meridian, not a 3D dynamic-retention claim."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scripts import artifact_json
from scripts.variational_dissipation import quadrature_rule
from work import n09_branch_matrix_probe as loader,n09_offaxis_audit as audit


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh figure required')
    fixture=Path('work/n09-supported-wave-v2-free8/summary.json');source=Path('work/n09-offaxis-static-continuation-v1/summary.json')
    saved=json.loads(source.read_text());old,m,e,_,_=loader.load(fixture)
    if not saved['sources_unchanged'] or saved['protocol']['sources']!=loader.cp.a.source_manifest():raise ValueError('Unchanged saved physics required')
    fig,axes=plt.subplots(1,3,figsize=(12,4.6),sharex=True,sharey=True);g=e.guide
    fig.subplots_adjust(left=.07,right=.985,bottom=.25,top=.78,wspace=.12)
    opening=np.sqrt(g.groove_minor_radius**2-(g.groove_major_radius-g.outer_radius)**2)
    z=np.linspace(-opening,opening,301);rho=g.groove_major_radius-np.sqrt(g.groove_minor_radius**2-z*z)
    zz=np.r_[-g.half_width,z,g.half_width];rr=np.r_[g.outer_radius,rho,g.outer_radius]
    palette=['#147c66','#d17a0c','#bb3030'];markers=['o','s','^']
    for ax,angle in zip(axes,[0,20,25]):
        row=next(r for r in saved['rows'] if r['angle_deg']==angle and r['converged']);q=np.asarray(row['q']);mm=m.mechanical
        R,_=loader.cp.a.w.rotation(q[3:6]);axis=R@np.asarray(mm.guide_axis)
        center=q[:3]+R@(np.asarray(g.center)+np.asarray(mm.carriage_slope)*(q[6]-mm.carriage_reference_length))
        points=loader.cp.a.w.kinematics(mm,q)[3];nodes,weights=quadrature_rule(e.order);groups=[[],[],[]]
        for i in range(mm.cells):
            for node in nodes:
                fraction=(node+1)/2;delta=(1-fraction)*points[i]+fraction*points[i+1]-center
                depth,normal,patch=audit.contact_patch(delta,axis,g,mm.diameter/2)
                if depth>0:
                    axial=float(delta@axis);radial=float(np.linalg.norm(delta-axial*axis))
                    groups[0 if patch==0 else 1 if patch in (5,6) else 2].append((axial*1000,radial*1000))
        ax.fill_between(zz*1000,rr*1000,23,color='#c8cdd1');ax.plot(zz*1000,rr*1000,color='#40474d',lw=1.5)
        for group,color,marker,name in zip(groups,palette,markers,['Groove','Corner','Rim / side']):
            if group:ax.scatter(*np.asarray(group).T,s=12,color=color,marker=marker,label=name,alpha=.75)
        ax.set_title(f'{angle}° outgoing line');ax.set_xlabel('Along guide axle (mm)');ax.grid(alpha=.15)
        ax.set_aspect('equal');ax.set_xlim(-8.5,10);ax.set_ylim(24.5,34.5)
        ax.text(.04,.96,f'Brake: {abs(row["brake_reaction_Nm"]):.1f} N m',transform=ax.transAxes,va='top',fontsize=10)
    axes[0].set_ylabel('Distance from guide axis (mm)')
    handles,labels=axes[-1].get_legend_handles_labels();fig.legend(handles,labels,loc='upper center',bbox_to_anchor=(.5,.92),ncol=3,frameon=False)
    fig.suptitle('The rope moves from groove loading toward corner and rim loading',fontsize=13)
    fig.supxlabel('Dots are rope centreline contact samples, not the rope surface. Grey is guide material.\nSaved supported static states; penalty compliance is assumed. Retention and wear are unqualified.',fontsize=10,y=.025)
    args.output.mkdir();fig.savefig(args.output/'guide-contact.png',dpi=160);fig.savefig(args.output/'guide-contact.svg')
    paths=[source,fixture,Path(__file__),Path(audit.__file__)]
    (args.output/'provenance.json').write_text(artifact_json.dumps(dict(scope=__doc__,inputs={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in paths},physical_sources=loader.cp.a.source_manifest())),encoding='utf-8')


if __name__=='__main__':main()
