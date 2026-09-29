"""Exact-geometry diagnostic picture, not a moving mechanism rendering."""
from pathlib import Path
import hashlib,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle,Wedge
from scripts import n09_spool_route as route


def main():
    out=Path('work/n09-spooling-figure-v2')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir();src=Path('work/n09-radius-correction-v1/summary.json');r=json.loads(src.read_text())
    radius=r['radius_at_8m_m']['corrected'];lead=np.sqrt(.1**2-radius**2);g=[0.,.08,.1]
    plt.rcParams.update({'font.size':11})
    fig,(ax,bx)=plt.subplots(1,2,figsize=(11,4.9),layout='constrained')
    fig.suptitle('Two winding-geometry issues — static diagnostics\nNot a qualified level-wind or complete physical route',fontsize=13)
    for x,style,label in ((-.0575,'-','far edge'),(0.,'--','centre'),(.0575,':','near edge')):
        t=route.tangent([0,0,0],[0,1,0],radius,x,g)
        ax.plot(np.array([x,.08])*1000,[0,lead*1000],style,lw=2,label=f'{label}: {abs(np.degrees(t.fleet_rad)):.1f}°')
        ax.plot(x*1000,0,'o',color='black',ms=4)
    ax.plot([-60,60],[0,0],color='0.4',lw=6);ax.plot(80,lead*1000,'s',color='black',ms=7)
    ax.annotate('fixed outlet',(80,lead*1000),xytext=(35,100),arrowprops={'arrowstyle':'->'},fontsize=11)
    ax.set(xlabel='Axial pickup position (mm)',ylabel='Perpendicular tangent lead (mm)',title='Unfolded tangent span at 8 m deployed',xlim=(-70,95),ylim=(-10,115))
    ax.legend(loc='upper left',fontsize=10);ax.grid(alpha=.2);ax.set_aspect('equal',adjustable='box')
    # Local cross section near empty: one rope, not a physically layered pack.
    for cx,name,centre,color in ((0.,'Old mapping',40.,'#bb4433'),(22.,'Corrected mapping',45.5,'#167d9a')):
        bx.add_patch(Wedge((cx,0),43.,80,100,width=3.,facecolor='0.7',edgecolor='0.4'))
        bx.add_patch(Circle((cx,centre),2.5,facecolor=color,alpha=.65,edgecolor=color))
        bx.text(cx,50,name,ha='center',fontsize=11)
        bx.text(cx,35.5,f'R = {centre:g} mm',ha='center',fontsize=11)
    bx.axhline(43.,color='0.5',ls='--',lw=.7);bx.text(11,43.6,'barrel outer surface',ha='center',fontsize=10)
    bx.set(xlim=(-10,32),ylim=(33,53),xlabel='Local cross-section offset (mm)',ylabel='Radial position (mm)',title='Near-empty rope: 5 mm diameter')
    bx.set_aspect('equal',adjustable='box');bx.set_xticks([])
    fig.savefig(out/'geometry.png',dpi=170,bbox_inches='tight');fig.savefig(out/'geometry.svg',bbox_inches='tight')
    (out/'provenance.json').write_text(json.dumps(dict(source=str(src),sha256=hashlib.sha256(src.read_bytes()).hexdigest(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),indent=2),encoding='utf-8')


if __name__=='__main__':main()
