import unittest
import numpy as np
from simulation.src.odm_sim import r13_hermite_span as m
from simulation.tests.test_r13_storage_chain import fixture
from simulation.src.odm_sim import r13_storage_chain as chain


class HermiteSpanTests(unittest.TestCase):
    def test_single_cell_recovers_existing_closed_feed_geometry(self):
        model,s=fixture(); q=np.array(s.q); h=q[12]-q[15]; n=len(q)
        left=chain.feed_point(model,q,0.); right=chain.feed_point(model,q,1.)
        tangent_jac=[]
        for u in (0.,1.):
            jac=np.zeros((3,n))
            for k in range(n):
                z=q.astype(complex); z[k]+=1j*1e-25; jac[:,k]=chain.feed_point(model,z,u)[3].imag/1e-25
            tangent_jac.append(jac)
        data=(np.array((left[0],right[0])),np.array((left[3],right[3])),np.array((left[1],right[1])),np.array(tangent_jac),q[15],q[12],np.eye(n)[15],np.eye(n)[12])
        for u in np.linspace(0,1,9):
            reference=chain.feed_point(model,q,u); row=m.point(*data,0,float(u))
            for key,value in zip(('point','geometric','material','tangent'),reference):
                np.testing.assert_allclose(row[key],value,atol=1e-13,rtol=1e-13)

    def test_moving_material_label_finite_difference(self):
        rng=np.random.default_rng(131901); cells=3; n=6*(cells+1)+2
        q=rng.normal(size=n)*.1; q[-2:]=(1.,3.)
        for k in range(cells+1): q[6*k:6*k+3]+=(k*.7,0.,0.); q[6*k+3:6*k+6]+=(1.,0.,0.)
        data=m.nodal_data(q,cells,n-2,n-1); cell=1; u=.37; row=m.point(*data,cell,u); label=row['label']
        for k in range(n):
            values=[]
            for sign in (-1,1):
                z=q.copy(); z[k]+=sign*1e-6
                fraction=(label-z[-2])/(z[-1]-z[-2]); local=fraction*cells-cell
                values.append(m.point(*m.nodal_data(z,cells,n-2,n-1),cell,float(local))['point'])
            np.testing.assert_allclose((values[1]-values[0])/2e-6,row['material'][:,k],atol=5e-10,rtol=1e-7)
        for k in range(cells-1):
            a=m.point(*data,k,1.); b=m.point(*data,k+1,0.)
            for key in ('point','material','tangent'): np.testing.assert_allclose(a[key],b[key],atol=1e-13)

    def test_exact_cubic_refinement_preserves_energy_and_mass_pullback(self):
        # One fixed-label cubic curve represented by 1,2,4,8 elements.
        n=12; rng=np.random.default_rng(131902); q=rng.normal(size=n)*.1; q[6]+=2.; q[3]+=1.; q[9]+=1.
        g=np.zeros((2,3,n)); d=g.copy(); g[0,:,:3]=np.eye(3); d[0,:,3:6]=np.eye(3); g[1,:,6:9]=np.eye(3); d[1,:,9:12]=np.eye(3)
        data=(q.reshape(2,2,3)[:,0],q.reshape(2,2,3)[:,1],g,d,0.,2.,np.zeros(n),np.zeros(n))
        baseline=m.integrals(*data,.2,100.)
        for cells in (2,4,8):
            nodes=[m.point(*data,0,float(u)) for u in np.linspace(0,1,cells+1)]
            tangents=[]
            for u in np.linspace(0,1,cells+1):
                # Fixed labels: tangent derivative is the spatial derivative of geometric Jacobian.
                h=2.; jac=((6*u*u-6*u)*g[0]+(3*u*u-4*u+1)*h*d[0]+(-6*u*u+6*u)*g[1]+(3*u*u-2*u)*h*d[1])/h
                tangents.append(jac)
            refined=(np.array([x['point'] for x in nodes]),np.array([x['tangent'] for x in nodes]),np.array([x['geometric'] for x in nodes]),np.array(tangents),0.,2.,np.zeros(n),np.zeros(n))
            matrix,potential=m.integrals(*refined,.2,100.,order=16)
            np.testing.assert_allclose(matrix,baseline[0],atol=2e-15,rtol=1e-13)
            self.assertLess(abs(potential-baseline[1]),1e-7)


if __name__=='__main__': unittest.main()
