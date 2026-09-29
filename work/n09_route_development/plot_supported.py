"""Saved-state scientific figure: projected geometry, not a motion animation."""
import hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator,FormatStrFormatter
from matplotlib.patches import Rectangle,Circle
from scripts import n04_model as a

source=Path('work/n09-routed-supported-initial16-v1/summary.json');r=json.loads(source.read_text());c=r['input']
if not r['completed']:raise ValueError('Completed static initialization required')
m,e,initial,_=a.build(c);mm=m.mechanical;q=np.asarray(r['state']['drive']['q']);points=a.w.kinematics(mm,q)[3]
center=a.e.point(mm,q,a.e.Point('upper',e.guide.center))[0];person=q[-8:-5];shift=q[:3]-np.asarray(initial.drive.q)[:3]
fig,axes=plt.subplots(1,3,figsize=(14,6.4),gridspec_kw=dict(width_ratios=[1,1.15,1.45]));fig.patch.set_facecolor('#fafbfc')
for ax in axes:
    ax.set_facecolor('#fafbfc');ax.grid(alpha=.18);ax.tick_params(labelsize=10)
    ax.spines[['top','right']].set_visible(False)
for ax,dim in zip(axes[:2],(0,2)):
    ax.plot(points[:,dim],points[:,1],'-',color='#176c91',lw=2,label='Resolved cable')
    ax.plot(*np.array(r['report']['receiver_anchor_m'])[[dim,1]],marker='s',color='#222222',ms=6)
    ax.add_patch(Rectangle((person[dim]-.5*c['person']['dimensions_m'][dim],person[1]-.85),c['person']['dimensions_m'][dim],1.7,
        facecolor='#dce8df',edgecolor='#426b52',alpha=.7))
    ax.scatter([person[dim]],[person[1]],c='#426b52',s=28,zorder=3)
    for row in c['package']['components']:
        if row['owner']!='equipment':continue
        p=np.array(row['center_m'])+shift;extent=np.abs(np.array(row['rotation']))@(np.array(row['dimensions_m'])/2)
        ax.add_patch(Rectangle((p[dim]-extent[dim],p[1]-extent[1]),2*extent[dim],2*extent[1],fill=False,edgecolor='#777777',alpha=.5,lw=.7))
    for spring in e.base.springs:
        x=a.e.point(mm,q,spring.a)[0];y=a.e.point(mm,q,spring.b)[0];ax.plot([x[dim],y[dim]],[x[1],y[1]],color='#af6825',lw=2)
    ax.set_xlabel(('X: left/right (m)' if dim==0 else 'Z: front/back (m)'),fontsize=11);ax.set_ylabel('Y: height (m)',fontsize=11)
    ax.set_ylim(person[1]-1.,points[-1,1]+.45);ax.set_xlim(-.65,.65)
axes[0].set_title('Full load path · front projection',fontsize=12)
axes[0].annotate('Finite receiver\n1,630.87 N upward',xy=points[-1,:2],xytext=(.05,6.7),fontsize=10,arrowprops=dict(arrowstyle='-',color='#444'))
axes[0].annotate('120 kg person\n+ 2 kg harness',xy=person[:2],xytext=(.05,1.55),fontsize=10,arrowprops=dict(arrowstyle='-',color='#444'))
axes[1].set_title('Side projection · actual offsets',fontsize=12)
axes[1].annotate('Cable lies ahead\nof the body proxy',xy=points[4,[2,1]],xytext=(-.60,3.3),fontsize=10,arrowprops=dict(arrowstyle='-',color='#444'))
axes[1].text(-.59,5.7,'Grey outlines: equipment proxies\nNot clearance-qualified solids',fontsize=10)
ax=axes[2];ax.plot(points[:19,0],points[:19,1],'-o',color='#176c91',ms=3,lw=1.8)
ax.add_patch(Circle(center[:2],e.guide.outer_radius,facecolor='#dde1e5',edgecolor='#5b6470',alpha=.8))
ax.add_patch(Circle(center[:2],e.guide.groove_major_radius-e.guide.groove_minor_radius,fill=False,edgecolor='#5b6470',ls=':'))
ax.plot(points[:19,0],points[:19,1],'-o',color='#176c91',ms=3,lw=1.8)
ax.scatter(*points[0,:2],marker='s',color='#222',s=30)
ax.annotate('Drum-side outlet',xy=points[0,:2],xytext=(points[0,0]-.028,points[0,1]-.025),fontsize=10,arrowprops=dict(arrowstyle='-',color='#444'))
ax.annotate('Guide wheel\nfinite spin inertia',xy=center[:2],xytext=(center[0]+.055,center[1]-.035),fontsize=10,arrowprops=dict(arrowstyle='-',color='#444'))
ax.set_xlim(center[0]-.07,center[0]+.12);ax.set_ylim(center[1]-.075,center[1]+.12);ax.set_aspect('equal')
ax.set_title('Loaded bend · local cable elements',fontsize=12);ax.set_xlabel('X (m)',fontsize=11);ax.set_ylabel('Y (m)',fontsize=11)
ax.xaxis.set_major_locator(MaxNLocator(4));ax.xaxis.set_major_formatter(FormatStrFormatter('%.2f'))
fig.suptitle('Routed static equilibrium with straps and a finite receiver',fontsize=17,y=.98)
fig.text(.5,.07,'STATIC STATE ONLY  |  Body sideways motion and attitude are externally guided; vertical motion is free.',ha='center',fontsize=11)
fig.text(.5,.032,'Full views expand X/Z for legibility. No fit, clearance, routed-motion or hardware-use qualification is shown.',ha='center',fontsize=11,color='#7e3f22')
fig.subplots_adjust(top=.88,bottom=.19,wspace=.42)
out=Path('work/n09-routed-supported-figure-v2')
if out.exists():raise ValueError('Fresh output required')
out.mkdir(parents=True);fig.savefig(out/'routed-static.png',dpi=160);fig.savefig(out/'routed-static.svg')
(out/'summary.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),plot_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope='Projected geometry from saved static state; not a motion or fit qualification'),indent=2),encoding='utf-8')
