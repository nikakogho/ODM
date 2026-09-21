"""Independent hydrostatic-cell oracle for the current cable boundary flux."""
import numpy as np
from scripts import ale_flux_reel as cable,directional_drive_candidate as directional


def probe(cells,gravity=9.81,flux='scalar'):
    if type(cells) is not int or not 2<=cells<=128 or type(gravity) not in (int,float) or not np.isfinite(gravity) or gravity<0 or flux not in ('scalar','directional'):
        raise ValueError('Bounded cells, finite gravity and explicit flux required')
    m=cable.Model(material=cable.f.Material(ea=2.5e6,density=.015),cells=cells,gravity=(0.,-float(gravity),0.));length=1.;rho=m.material.density;ea=m.material.ea;h=length/cells
    # Analytic vertical tensile stress: dT/ds = rho*g. Cell-center samples.
    stress=1000.+rho*gravity*(np.arange(cells)+.5)*h
    gradients=np.zeros((cells,3));gradients[:,1]=1.+stress/ea
    y=cable.initial(m,length=length,speed=0.,gradient=(0.,1.001,0.))
    y[14:14+3*cells]=gradients.ravel();y[8:11]=h*gradients.sum(axis=0)
    dy,row=(cable.evaluate if flux=='scalar' else directional.evaluate)(m,y)
    dg=dy[14:14+3*cells].reshape(cells,3);dv=dy[14+3*cells:].reshape(cells,3)
    expected_acceleration=np.zeros_like(dv);expected_acceleration[[0,-1],1]=-gravity/2
    expected_gradient=np.zeros_like(dg);expected_gradient[0,1]=gravity/(2*np.sqrt(ea/rho));expected_gradient[-1,1]=-expected_gradient[0,1]
    # Boundary traction uses the cell-center stress, not the analytic face stress.
    analytic_faces=np.array([1000.,1000.+rho*gravity*length])
    face_error=np.linalg.norm(row['endpoint_tractions'],axis=1)-analytic_faces
    return dict(cells=cells,gravity_m_s2=gravity,flux=flux,density_kg_m=rho,ea_N=ea,length_m=length,
        cable_gradient_derivative_per_s=dg.tolist(),cable_acceleration_m_s2=dv.tolist(),
        analytic_current_boundary_acceleration_m_s2=expected_acceleration.tolist(),
        analytic_current_boundary_gradient_derivative_per_s=expected_gradient.tolist(),
        maximum_acceleration_oracle_error_m_s2=float(np.max(abs(dv-expected_acceleration))),
        maximum_gradient_oracle_error_per_s=float(np.max(abs(dg-expected_gradient))),
        maximum_cable_acceleration_m_s2=float(np.max(abs(dv))),
        integrated_absolute_acceleration_m2_s2=float(h*np.sum(np.linalg.norm(dv,axis=1))),
        analytic_integrated_boundary_residual_m2_s2=length*gravity/cells,
        endpoint_traction_error_N=face_error.tolist(),analytic_endpoint_traction_error_N=[rho*gravity*h/2,-rho*gravity*h/2],
        closure_m=np.asarray(row['closure']).tolist(),
        scope='Current-operator diagnosis, not a repaired well-balanced scheme. Hydrostatic continuum center samples produce boundary residuals; no endpoint/body equilibrium or transient integration claimed.')
