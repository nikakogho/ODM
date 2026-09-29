"""Actual input geometry projected along the vertical drum axis."""
import argparse,json,itertools
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Circle
from scipy.spatial import ConvexHull
from scripts.n09_direct_package import reference


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh figure output required')
    old=json.loads(Path('work/n09-direct-initial16-v2/summary.json').read_text())['input'];new=reference()
    fig,axes=plt.subplots(1,2,figsize=(11.5,6.2));fig.subplots_adjust(left=.08,right=.98,bottom=.31,top=.82,wspace=.26)
    colors={'guide':'#b6750d','carriage':'#ac4a40','screw':'#6456a8','rail':'#688e82'}
    for ax,c,title in zip(axes,(old,new),('Before: plate crosses the rope','After: plate and screw move sideways')):
        rows={r['name']:r for r in c['package']['components']};drum=rows['left_drum'];D=np.array(drum['center_m'])[[0,2]]
        ax.add_patch(Circle(D,c['package']['drum']['flange_radius_m'],color='#e0e5eb',zorder=0))
        ax.add_patch(Circle(D,.043,fill=False,color='#56606b',lw=1.3,label='Drum barrel / flange'))
        for name,key in [('left_carriage','carriage'),('left_traverse_screw','screw'),('left_traverse_rails','rail')]:
            r=rows[name];corners=np.array(list(itertools.product((-1,1),repeat=3)))*np.array(r['dimensions_m'])/2
            pts=(corners@np.array(r['rotation']).T+np.array(r['center_m']))[:,[0,2]];hull=ConvexHull(pts)
            ax.add_patch(Polygon(pts[hull.vertices],color=colors[key],alpha=.35,label=key.title()))
        g=np.array(c['rolling_guide']['center_assembly_m']);axis=np.array(c['guide_rotor']['axis_assembly']);rad=np.cross([0,1,0],axis)
        ax.plot([g[0]-.030*rad[0],g[0]+.030*rad[0]],[g[2]-.030*rad[2],g[2]+.030*rad[2]],lw=5,color=colors['guide'],label='Sheave (edge-on)')
        P=np.array(c['outlet_assembly_m']);rope=np.array([-.2,.15]);ax.plot([P[0],g[0],rope[0]],[P[2],g[2],rope[1]],color='#247aaf',lw=2,ls='--',label='Projected rope route')
        ax.scatter(*rope,color='#247aaf',s=55,zorder=5);ax.annotate('Rope travels upward\nout of the page',rope,xytext=(-.125,.19),arrowprops=dict(arrowstyle='->',color='#444'),fontsize=9,ha='center')
        ax.set(xlim=(-.39,-.08),ylim=(-.08,.24),xlabel='Assembly X (m)',ylabel='Assembly Z (m)',title=title);ax.set_aspect('equal');ax.grid(alpha=.15)
    handles,labels=axes[1].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',bbox_to_anchor=(.5,.09),ncol=3,frameon=False)
    fig.suptitle('Direct-route layout: view along the vertical drum axis',fontsize=15)
    fig.text(.5,.047,'Provisional geometry, not a build drawing. Guide supports, launcher, fits and strength remain to be qualified.',ha='center',fontsize=10)
    args.output.mkdir(parents=True);fig.savefig(args.output/'layout.png',dpi=170);fig.savefig(args.output/'layout.svg')


if __name__=='__main__':main()
