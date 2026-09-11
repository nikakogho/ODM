import unittest
from dataclasses import replace
import numpy as np
from scripts.run_supported_flux_reference import fixture
from scripts import flux_interval_candidate as solver
from scripts import flux_event_candidate as hybrid


def rigid_coordinates(y,cells):
    size=14+6*cells;y=np.asarray(y)
    return np.r_[y[:size],y[[size,size+1,size+3,size+4,size+5]],y[size+6:size+13],y[size+15:size+17]]


class ConnectedIntervalTests(unittest.TestCase):
    def test_weak_clutch_slip_reverses_without_false_stick(self):
        m,s=fixture(4);y=np.array(s.physical);y[40]=2.;s=replace(s,physical=tuple(y));end,row=hybrid.advance(m,s,.0001,clutch_capacity=1.,brake_capacity=0.)
        self.assertEqual(end.modes,(-1,2));self.assertEqual([e['kind'] for e in end.events],['zero_slip']);self.assertGreater(end.physical[51],0.);self.assertLess(abs(row['energy_error']),1e-6)

    def test_locked_clutch_recovers_independent_rigid_reference(self):
        m,s=fixture(4);end,row=solver.advance(m,s,.0001,clutch_capacity=1000.,brake_capacity=0.,duty=-.1,tolerance=1e-10);y=rigid_coordinates(s.physical,4);dt=1e-7
        def rhs(z):return solver.h.drive.rigid.evaluate(m,z,-.1)[0]
        for _ in range(1000):
            a=rhs(y);b=rhs(y+dt*a/2);c=rhs(y+dt*b/2);d=rhs(y+dt*c);y+=dt*(a+2*b+2*c+d)/6
        self.assertEqual(end.modes,(0,2));np.testing.assert_allclose(rigid_coordinates(end.physical,4),y,atol=1e-6,rtol=0.);self.assertLess(abs(row['energy_error']),1e-6)
        r=solver.h.drive.rigid.reel.geometry(m.mechanical,end.physical[6])['radius'];self.assertEqual(end.physical[40],end.physical[7]/r)

    def test_current_command_changes_reel_through_connected_clutch(self):
        m,s=fixture(4);a,_=solver.advance(m,s,.0001,clutch_capacity=1000.,brake_capacity=0.,duty=-.1,tolerance=1e-10);b,_=solver.advance(m,s,.0001,clutch_capacity=1000.,brake_capacity=0.,duty=0.,tolerance=1e-10)
        self.assertLess(a.physical[38],b.physical[38]);self.assertGreater(b.physical[7]-a.physical[7],1e-10)


if __name__=='__main__':unittest.main()
