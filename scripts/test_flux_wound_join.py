import unittest
from dataclasses import replace
import numpy as np
from scripts import flux_split_drive as split,flux_drive_checkpoint as restart


class WoundJoinTests(unittest.TestCase):
    def model(self):
        m=split.Model();return replace(m,mechanical=replace(m.mechanical,winding=split.rigid.reel.storage.Winding()))

    def test_wound_locked_limit_and_radius_derivative_constraint(self):
        m=self.model();a=split.rigid.initial(m,speed=.2);b=split.initial(m,speed=.2);size=14+6*m.mechanical.cells;geometry=split.rigid.reel.geometry(m.mechanical,b[6]);r=geometry['radius'];b[size+2]=b[7]/r
        da,ra=split.rigid.evaluate(m,a,.1);db,rb=split.evaluate(m,b,.1,(100.,0.))
        np.testing.assert_allclose(da[:size],db[:size],atol=1e-11,rtol=0.);self.assertAlmostEqual(ra['energy'],rb['energy'],places=9)
        self.assertLess(abs(db[size+2]-db[7]/r+b[7]**2*geometry['radius_derivative']/r**2),1e-11)

    def test_wound_energy_derivative_and_input_roundtrip(self):
        m=self.model();y=split.rigid.initial(m,speed=.2);size=14+6*m.mechanical.cells;mechanical=y[:size];dy,row=split.rigid.reel.evaluate(m.mechanical,mechanical,3.);eps=1e-6
        before=split.rigid.reel.evaluate(m.mechanical,mechanical-eps*dy,3.)[1];after=split.rigid.reel.evaluate(m.mechanical,mechanical+eps*dy,3.)[1]
        self.assertAlmostEqual((after['energy']-before['energy'])/(2*eps),row['external_power']-row['numerical_energy_defect_rate'],places=8)
        schedule=[dict(time=0.,duty=0.,connected=True,isolated=False,dump=False)];energy=split.rigid.evaluate(m,y)[1]['accounted'];doc=restart.pack(m,y,0.,0.,energy,schedule);restored=restart.unpack(restart.contract.canonical(doc));self.assertEqual(restored[0],m);np.testing.assert_array_equal(restored[1],y)


if __name__=='__main__':unittest.main()
