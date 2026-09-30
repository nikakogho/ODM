"""Source-bound orthographic envelope figure, no fabricated or dynamic pose."""
import hashlib,itertools,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Patch
import numpy as np
from scipy.spatial import ConvexHull


def main():
    out=Path('work/n10-combined-package-figure-v2')
    if out.exists():raise ValueError('Fresh figure directory required')
    source=Path('work/n10-disconnect-package-v2/candidate.json');summary=source.with_name('summary.json')
    doc=json.loads(source.read_bytes());result=json.loads(summary.read_bytes());rows=doc['components']
    colors=dict(other='#a4abb3',drive='#426a99',clutch='#c36b12',air='#237c6a')
    def group(r):
        if r['name'].startswith(('air_tank_','air_buffer_','air_regulator_')):return 'air'
        if r['name'].endswith('hub_bearings_disconnect'):return 'clutch'
        if r['group'] in ('motor','gear','limiter','drum','disc'):return 'drive'
        return 'other'
    fig,axes=plt.subplots(1,2,figsize=(11,7));fig.subplots_adjust(top=.79,bottom=.18,wspace=.26)
    for ax,horizontal,title in zip(axes,(0,2),('Front: X / Y','Side: Z / Y')):
        for r in sorted(rows,key=lambda r:('other','drive','air','clutch').index(group(r))):
            if r['group']=='pneumatic_gas':continue
            points=np.asarray(r['center_m'])+(np.asarray(list(itertools.product((-1,1),repeat=3)))*np.asarray(r['dimensions_m'])/2)@np.asarray(r['rotation']).T
            projected=points[:,[horizontal,1]];hull=ConvexHull(projected)
            g=group(r);ax.add_patch(Polygon(projected[hull.vertices],facecolor=colors[g],edgecolor=colors[g],alpha=.12 if g=='other' else .5,linewidth=.8))
        ax.autoscale();ax.margins(.1);ax.set_aspect('equal');ax.set_title(title,fontsize=12);ax.set_xlabel(('X' if horizontal==0 else 'Z')+' [m]');ax.set_ylabel('Y [m]');ax.grid(alpha=.15)
    get=lambda name:next(r for r in rows if r['name']==name)
    clutch=get('left_hub_bearings_disconnect');tank=get('air_tank_5L_dry')
    axes[0].annotate('Two tooth clutches',xy=(clutch['center_m'][0],clutch['center_m'][1]),xytext=(.5,.92),textcoords='axes fraction',ha='center',fontsize=10,arrowprops=dict(arrowstyle='->',color=colors['clutch']))
    axes[1].annotate('5 L tank\n(dry envelope)',xy=(tank['center_m'][2],tank['center_m'][1]),xytext=(.78,.85),textcoords='axes fraction',ha='center',fontsize=10,arrowprops=dict(arrowstyle='->',color=colors['air']))
    fig.suptitle('The combined package is still large and incomplete',fontsize=16,y=.97)
    fig.text(.5,.91,f"{result['total_installed_kg']:.2f} kg provisional equipment  |  120 kg person not shown",ha='center',fontsize=12)
    fig.legend(handles=[Patch(facecolor=colors[g],alpha=.5,label=label) for g,label in [('drive','Drivetrain'),('clutch','Added tooth clutches'),('air','Air vessels / regulator'),('other','Other component envelopes')]],loc='upper center',bbox_to_anchor=(.5,.88),ncol=4,frameon=False,fontsize=10)
    fig.text(.5,.095,'113 mm upstream relocation per side; 44 mm connecting span still undesigned.',ha='center',fontsize=11)
    fig.text(.5,.055,'Static box proxies, not a fitted wearable or complete BOM. No moving-clearance or load-path pass.',ha='center',fontsize=10)
    out.mkdir();fig.savefig(out/'combined-package.png',dpi=170)
    (out/'sources.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source,summary,Path(__file__))},indent=2),encoding='utf-8')


if __name__=='__main__':main()
