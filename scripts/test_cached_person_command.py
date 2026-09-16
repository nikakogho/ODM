import unittest
import numpy as np
from scripts import cached_person_command as fast,supported_carrier_person as fixture


class CachedCommandTests(unittest.TestCase):
    def test_full_command_exact_for_random_states_and_stopping_times(self):
        m,y,_,info=fixture.initial(8);p=fast.person.build(m,y,info['required_output_torque_Nm']);rng=np.random.default_rng(13124)
        original_ref=fast.original.reference
        for t in (0.,.1,.2,.3,.4,.5,.7):
            for _ in range(8):
                z=y.copy();z[1]+=rng.normal()*.01;z[10]+=rng.normal()*.1;z[15:18]+=rng.normal(size=3)*.1
                z[m.drive_size+1]+=rng.normal()*.01;z[m.drive_size+m.person.size+1]+=rng.normal()*.1
                self.assertEqual(fast.command(p,m,t,z),fast.person.command(p,m,t,z))
        self.assertIs(fast.original.reference,original_ref)


if __name__=='__main__':unittest.main()
