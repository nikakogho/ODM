"""Saved-state diagnostic, explicitly not a completed motion visualization."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Line3DCollection
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import r13_penalty_jacobian_probe as g
from simulation.scripts.run_regression import manifest
from simulation.src.odm_sim.r13_reporting import dumps


def load_inputs(report_path,fixture_path,index):
    report_bytes=report_path.read_bytes(); fixture_bytes=fixture_path.read_bytes()
    report=json.loads(report_bytes); fixture_hash=hashlib.sha256(fixture_bytes).hexdigest()
    if report.get('fixture_sha256')!=fixture_hash:
        raise ValueError('Report does not certify this fixture hash; use a completed summary, not mutable partial output')
    row=report['rows'][index]; parameters=report['physical_parameters']
    if row.get('strain_width',0)!=0: raise ValueError('This diagnostic supports the unsmoothed tension law only')
    if not row['trace']: raise ValueError('No completed physical interval to visualize')
    fixture=next(r for r in json.loads(fixture_bytes)['rows'] if r['mesh']==row['mesh'])
    return report_bytes,fixture_bytes,row,parameters,fixture


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--report',required=True,type=Path); p.add_argument('--fixture',required=True,type=Path); p.add_argument('--row',type=int,default=0); p.add_argument('--output',required=True,type=Path); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing overwrite')
    before=manifest(); report_bytes,fixture_bytes,row,parameters,fixture=load_inputs(a.report,a.fixture,a.row)
    radius=parameters['radius_m']; stiffness=parameters['normal_line_stiffness_N_m2']; mu=parameters['mu']; ea=parameters['ea_N']
    x=np.array(row['final_positions']); v=np.array(row['final_velocity']); rest=np.array(fixture['reference_lengths']); omega=row['omega']; epsilon=row['epsilon']
    time=row['trace'][-1]['time']; strain=(np.linalg.norm(np.diff(x,axis=0),axis=1)-rest)/rest; tension=ea*np.maximum(strain,0.)
    complete=row['failure'] is None and row['restart_exact'] is True and abs(time-row['duration'])<=1e-12
    label='completed fixed-carrier test' if complete else 'incomplete run'
    normal=[]; slip=[]; cap_torque=[]
    for i in range(len(rest)):
        w,n,_,_,N,_=g.geometry(x[i],x[i+1],rest[i],stiffness,radius)
        point=w[0]*x[i]+w[1]*x[i+1]; arm=np.cross([0.,0.,1.],point)
        velocity=w[0]*v[i]+w[1]*v[i+1]-omega*arm; tangent=velocity-n*(n@velocity)
        normal.append(N); slip.append(np.linalg.norm(tangent)); cap_torque.append(mu*N*np.linalg.norm(arm))
    normal=np.array(normal); slip=np.array(slip); s=np.cumsum(rest)-rest/2
    a.output.mkdir(parents=True)
    (a.output/'input-report.json').write_bytes(report_bytes); (a.output/'input-fixture.json').write_bytes(fixture_bytes)
    summary={'source_report':str(a.report),'report_sha256':hashlib.sha256(report_bytes).hexdigest(),
             'time_s':time,'requested_duration_s':row['duration'],'complete_motion':complete,'mesh':row['mesh'],
             'shaft_speed_rad_s':omega,'tension_min_max_N':[float(tension.min()),float(tension.max())],
             'slack_edges':int(np.sum(strain<=0)),'near_zero_strain_edges':int(np.sum(abs(strain)<1e-8)),
             'active_contacts':int(np.sum(normal>0)),'slow_contacts_below_epsilon':int(np.sum((normal>0)&(slip<epsilon))),
             'sum_friction_torque_capacity_Nm':float(np.sum(cap_torque)),
             's_m':s,'tension_N':tension,'normal_N':normal,'relative_slip_m_s':slip,'strain':strain}
    fig,axes=plt.subplots(4,1,figsize=(10,9),sharex=True,layout='constrained')
    axes[0].plot(s,tension,color='#166e8a'); axes[0].set_ylabel('Axial tension [N]')
    axes[1].plot(s,normal/rest,color='#a76318'); axes[1].set_ylabel('Normal force /\nreference length [N/m]')
    axes[2].semilogy(s,np.maximum(slip,1e-12),color='#773e96'); axes[2].axhline(epsilon,color='black',linestyle='--',label='Friction regularization speed'); axes[2].set_ylabel('Relative slip [m/s]'); axes[2].legend(loc='upper left')
    axes[3].plot(s,strain,color='#166e8a'); axes[3].axhline(0,color='black',linewidth=.7); axes[3].set_yscale('symlog',linthresh=1e-8); axes[3].set_ylabel('Axial strain [-]'); axes[3].set_xlabel('Reference distance along the complete rope [m]')
    for axis in axes: axis.grid(alpha=.2)
    fig.suptitle(f'Contact diagnostic at {time*1000:.3f} ms — {label}\nFixed cylinder, provisional parameters; not the supported-body simulation',fontsize=12)
    fig.savefig(a.output/'contact-profile.png',dpi=150); plt.close(fig)
    fig=plt.figure(figsize=(9,7),layout='constrained'); ax=fig.add_subplot(projection='3d')
    lines=Line3DCollection(np.stack((x[:-1],x[1:]),axis=1),cmap='viridis',linewidths=2); lines.set_array(tension); ax.add_collection3d(lines)
    angle=np.linspace(0,2*np.pi,41); height=np.linspace(x[:,2].min(),x[:,2].max(),9); aa,zz=np.meshgrid(angle,height)
    ax.plot_wireframe(radius*np.cos(aa),radius*np.sin(aa),zz,color='gray',alpha=.2,linewidth=.6)
    for k,axis_label in enumerate(('x [m]','y [m]','z [m]')):
        getattr(ax,('set_xlim','set_ylim','set_zlim')[k])(x[:,k].min()-.005,x[:,k].max()+.005)
        getattr(ax,('set_xlabel','set_ylabel','set_zlabel')[k])(axis_label)
    ax.set_box_aspect(np.ptp(x,axis=0)+.01); ax.scatter(*x[[0,-1]].T,color='#b01e32',s=30,label='Rope endpoints'); ax.legend(loc='upper left')
    fig.colorbar(lines,ax=ax,shrink=.6,label='Axial tension [N]'); ax.set_title(f'Saved rope geometry at {time*1000:.3f} ms\nNo exaggerated deformation; {label}')
    fig.savefig(a.output/'contact-geometry.png',dpi=150); plt.close(fig)
    summary['source_manifest']=before; summary['sources_unchanged']=before==manifest()
    (a.output/'summary.json').write_text(dumps(summary)); print(dumps({k:v for k,v in summary.items() if k not in ('s_m','tension_N','normal_N','relative_slip_m_s','strain','source_manifest')}))
