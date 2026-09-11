import unittest
import numpy as np
from scipy.linalg import expm
from scripts.material_transport_oracle import operators


class TransportTests(unittest.TestCase):
    def test_exact_nyquist_growth_in_second_order_form(self):
        n=16;mass,d,a,b=operators(n);nyquist=(-1.)**np.arange(n)
        np.testing.assert_allclose(d@nyquist,0.,atol=1e-12)
        rate=np.sqrt(12)*n;mode=np.r_[nyquist,rate*nyquist]
        np.testing.assert_allclose(a@mode,rate*mode,atol=1e-9)
        self.assertLess(max(abs(np.linalg.eigvals(b).real)),1e-10)

    def test_smooth_exact_translation_refines(self):
        errors=[]
        for n in (8,16,32):
            _,_,_,a=operators(n);x=np.arange(n)/n;end=expm(a*.1)@np.r_[np.sin(2*np.pi*x),np.zeros(n)]
            errors.append(max(abs(end[:n]-np.sin(2*np.pi*(x-.1)))))
        self.assertLess(errors[1],errors[0]*.4);self.assertLess(errors[2],errors[1]*.4)

    def test_material_velocity_energy_and_constant_fields(self):
        n=16;mass,d,_,a=operators(n)
        np.testing.assert_allclose(mass@d+d.T@mass,0.,atol=1e-12)
        initial=np.r_[np.ones(n),2*np.ones(n)];end=expm(a*.1)@initial
        np.testing.assert_allclose(end,np.r_[1.2*np.ones(n),2*np.ones(n)],atol=1e-12)


if __name__=='__main__':unittest.main()
