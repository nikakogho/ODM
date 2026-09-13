import unittest
from scripts.startup_session_parity import equivalent


class StartupParityTests(unittest.TestCase):
    def test_serialization_representation_and_key_order(self):
        self.assertTrue(equivalent({'state':(1.,2.),'modes':(0,2)},{'modes':[0,2],'state':[1.,2.]}))

    def test_physics_change_not_hidden(self):
        self.assertFalse(equivalent({'state':(1.,2.)},{'state':[1.,2.0000000001]}))
        self.assertFalse(equivalent({'mode':True},{'mode':1}))

    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError):equivalent({'x':float('nan')},{'x':float('nan')})


if __name__=='__main__':unittest.main()
