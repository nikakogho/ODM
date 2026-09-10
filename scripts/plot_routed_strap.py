"""Geometry-only check of an explicit routed-strap fixture, from model outputs."""
import argparse,json,sys
from dataclasses import asdict
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import body_winding_join as j,articulated_body as b
from experiments import variational_winding as w

p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():p.error('Refusing overwrite')
a.output.mkdir(parents=True)
person=b.Model((b.Segment(-1,120.,(8.,10.,8.)),),gravity=(0.,0.,0.));strap=j.RoutedStrap((0.,0.,0.),0,(.35,.12,.04),.6,100.,2.,0,.2,.05);m=j.Model(w.Model(cells=1,ea=100.,dry_mass=40.),person,routed_straps=(strap,))
q,v=j.initial(m,person_position=(.4,-.1,0.));n=m.mechanical.size;start=j.e.point(m.mechanical,q[:n],j.e.Point('upper',strap.chassis_point))[0];end=b.point(person,q[n:],0,strap.body_point)[0];center=b.frames(person,q[n:])[0][2];path=j.routing.route(start,end,center,strap.radius);row=j.evaluate(m,q,v)['routed_straps'][0]
u=(path['tangent_a']-center)/strap.radius;z=(path['tangent_b']-center)/strap.radius;angle=path['contact_angle'];direction=(z-np.cos(angle)*u)/np.sin(angle);angles=np.linspace(0.,angle,100);arc=center+strap.radius*(np.cos(angles)[:,None]*u+np.sin(angles)[:,None]*direction)
points=np.vstack((start,path['tangent_a'],arc,path['tangent_b'],end));fig,ax=plt.subplots(figsize=(10,5));ax.add_patch(Circle(center[:2],strap.radius,color='#7399b6',alpha=.2,label='Declared spherical body surface (XY projection)'))
ax.plot((start[0],end[0]),(start[1],end[1]),'--',color='#aa4444',lw=1.5,label='Straight route would pass through surface')
ax.plot(points[:,0],points[:,1],color='#ce7c20',lw=3,label='Calculated exterior strap route');ax.scatter((start[0],end[0]),(start[1],end[1]),color='#333333',zorder=5)
ax.annotate('Chassis attachment',start[:2],xytext=(-5,30),textcoords='offset points',ha='left');ax.annotate('Body-mounted endpoint',end[:2],xytext=(-5,30),textcoords='offset points',ha='right')
ax.set_aspect('equal');ax.set(xlabel='X (m)',ylabel='Y (m)',title='Explicit strap routing — synthetic spherical fixture, not measured anatomy');ax.grid(alpha=.15);ax.legend(loc='lower left',fontsize=9)
ax.text(.5,.24,f"Length {row['length']:.3f} m   |   Tension {row['load']:.1f} N   |   Ideal band pressure {row['pressure_pa']/1000:.2f} kPa",transform=ax.transAxes,ha='center',va='center',fontsize=9);ax.margins(x=.12,y=.5);fig.tight_layout();fig.savefig(a.output/'route.png',dpi=160)
record=dict(model=asdict(m),q=q.tolist(),v=v.tolist(),route={k:value.tolist() if isinstance(value,np.ndarray) else value for k,value in row.items()},scope='Geometry-only initial fixture; ideal thin frictionless band; pressure is not a tissue/safety prediction')
(a.output/'geometry.json').write_text(json.dumps(record,indent=2));print(a.output/'route.png')
