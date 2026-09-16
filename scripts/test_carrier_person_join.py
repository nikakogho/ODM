import unittest
from dataclasses import replace
import numpy as np
from scripts import carrier_person_join as join
from scripts.test_carrier_current_join import fixture


def model(straps=True):
    drive=fixture();drive=replace(drive,mechanical=replace(drive.mechanical,carrier=replace(drive.mechanical.carrier,dry_mass=40.,gravity=(0.,0.,0.))))
    b=join.legacy.b
    person=b.Model((b.Segment(-1,70.,(5.,6.,5.)),b.Segment(0,50.,(3.,4.,3.),(0.,-.2,0.),(0.,.2,0.),20.,1.)),gravity=(0.,0.,0.))
    bands=(join.legacy.Strap((.1,0.,.02),0,(.1,.1,.02),.25,1000.,4.),join.legacy.Strap((-.1,0.,-.02),0,(-.1,.1,-.02),.25,1000.,4.)) if straps else ()
    return join.Model(drive,person,straps=bands)


class CarrierPersonTests(unittest.TestCase):
    def test_separate_mass_ownership_and_unconnected_recovery(self):
        m=model(False);y=join.initial(m);n=m.drive_size;p=m.person.size
        a,ra=join.evaluate(m,y,.1)
        d,rd=join.current.evaluate(m.drive,y[:n],.1)
        body=join.legacy.b.evaluate(m.person,y[n:n+p],y[n+p:n+2*p])
        np.testing.assert_array_equal(a[:n],d);np.testing.assert_array_equal(a[n+p:n+2*p],body['acceleration'])
        self.assertAlmostEqual(ra['total_mass'],rd['total_mass']+120.)
        self.assertEqual(m.drive.mechanical.carrier.dry_mass,40.)

    def test_reciprocal_forces_and_potential_gradient(self):
        m=model();y=join.initial(m);n=m.drive_size;p=m.person.size
        y[n+3:n+6]=(.05,.02,-.03)
        f,heat,u,*_=join.environment(m,y[:n],y[n:n+p],y[n+p:n+2*p])
        q=np.r_[y[:9],y[n:n+p]];gradient=[]
        for i in range(len(q)):
            delta=np.zeros_like(q);delta[i]=1e-6
            def potential(z):
                d=y[:n].copy();d[:9]=z[:9]
                return join.environment(m,d,z[9:],y[n+p:n+2*p])[2]
            gradient.append(-(potential(q+delta)-potential(q-delta))/2e-6)
        np.testing.assert_allclose(f,gradient,atol=2e-7,rtol=1e-8)
        self.assertEqual(heat,0.)

    def test_current_balance_and_total_energy_directional_derivative(self):
        m=model();y=join.initial(m);n=m.drive_size;p=m.person.size
        y[:6]=(.02,.03,-.01,.05,-.02,.01);y[9:15]=(.01,.02,.03,.02,.01,-.01)
        y[n:n+3]=(.01,-.5,.02);y[n+3:n+6]=(.03,-.01,.02);y[n+p:n+2*p]=.01
        y[n-9:n]=1.;y[-1]=1.
        dy,row=join.evaluate(m,y,.03,(.02,.03))
        eps=1e-6
        plus=join.evaluate(m,y+eps*dy,.03,(.02,.03))[1]['accounted']
        minus=join.evaluate(m,y-eps*dy,.03,(.02,.03))[1]['accounted']
        self.assertLess(abs((plus-minus)/(2*eps)+row['numerical_energy_defect_rate']),2e-4)
        self.assertLess(abs(row['internal_port_balance']),1e-8)
        self.assertGreaterEqual(row['body_strap_heat_rate'],0.)

    def test_straps_change_clutch_reaction_before_mode_selection(self):
        base=model();m=replace(base,straps=(base.straps[0],));y=join.initial(m);y[15:18]=0.
        _,loaded=join.evaluate(m,y,0.,(1000.,1000.))
        _,free=join.current.evaluate(m.drive,y[:m.drive_size],0.,(1000.,1000.))
        self.assertGreater(max(abs(loaded['port_forces']-free['port_forces'])),1e-5)

    def test_invalid_gravity_and_state_shape_rejected(self):
        m=model()
        with self.assertRaises(ValueError):replace(m,person=replace(m.person,gravity=(0.,-9.81,0.)))
        y=join.initial(m)
        with self.assertRaises(ValueError):join.evaluate(m,y[:-1])

    def test_existing_routed_strap_law_is_reused_on_new_coordinates(self):
        m=model(False);strap=join.legacy.RoutedStrap((0.,0.,0.),0,(.35,.12,.04),.6,100.,2.,0,.2,.05)
        m=replace(m,routed_straps=(strap,));y=join.initial(m,person_position=(.4,-.1,0.))
        dy,row=join.evaluate(m,y,.03)
        self.assertGreater(row['routed_straps'][0]['contact_angle'],0.)
        self.assertGreater(row['routed_straps'][0]['load'],0.)
        self.assertLess(abs(row['internal_port_balance']),1e-8)
        self.assertEqual(len(dy),m.size)


if __name__=='__main__':unittest.main()
