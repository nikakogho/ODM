"""Spatial state visualization; cylinder geometry comes from saved guide inputs."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'results/r11/summary.json').read_text(encoding='utf-8'))['spatial'][-1]
fig=plt.figure(figsize=(14,6),layout='constrained'); ax=fig.add_subplot(121,projection='3d'); detail=fig.add_subplot(122)
for row in (data['snapshots'][0],data['snapshots'][len(data['snapshots'])//2],data['snapshots'][-1]):
    p=np.array(row['positions']); ax.plot(p[:,0],p[:,1],p[:,2],label=f'{1000*row["time"]:.0f} ms',lw=2)
for g in data['guides']:
    axis=np.array(g['axis']); helper=np.array((1.,0.,0.)) if abs(axis[0])<.9 else np.array((0.,1.,0.))
    u=np.cross(axis,helper); u/=np.linalg.norm(u); v=np.cross(axis,u)
    theta,z=np.meshgrid(np.linspace(0,2*np.pi,40),np.linspace(-g['half_length'],g['half_length'],2))
    points=np.array(g['center'])+z[:,:,None]*axis+g['radius']*(np.cos(theta)[:,:,None]*u+np.sin(theta)[:,:,None]*v)
    ax.plot_surface(points[:,:,0],points[:,:,1],points[:,:,2],color='gray',alpha=.18)
ax.set(xlabel='World x (m)',ylabel='World y (m)',zlabel='World z (m)',title='Spatial cable and guide geometry')
ax.set_box_aspect((.65,.2,.2)); ax.view_init(elev=25,azim=-60); ax.legend(loc='upper left',fontsize=8)
fig.suptitle('Saved physics states; translucent guides are inputs. Thin centerline model, not a manufacturing drawing.',fontsize=10)
first=np.array(data['snapshots'][0]['positions']); last=np.array(data['snapshots'][-1]['positions'])
detail.plot(last[:,0],1000*(last[:,1]-first[:,1]),'o-',label='Change in y')
detail.plot(last[:,0],1000*(last[:,2]-first[:,2]),'o-',label='Change in z')
detail.set(xlabel='Final world x (m)',ylabel='Displacement since first saved sample (mm)',title='The 10 ms motion is small: inspect it here')
detail.grid(alpha=.25); detail.legend()
fig.savefig(ROOT/'results/r11/spatial-guides.png',dpi=150)
plt.close(fig)
