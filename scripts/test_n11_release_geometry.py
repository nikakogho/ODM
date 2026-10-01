import unittest
import numpy as np
from work.n11_release_geometry import validate_rows


class Tests(unittest.TestCase):
    def test_complete_trace_shape(self):
        rows=np.zeros((21,169));np.testing.assert_array_equal(validate_rows(dict(completed=True,rows=rows),84,.2),rows)

    def test_incomplete_or_nonfinite_trace_rejected(self):
        for complete,rows in [(False,np.zeros((21,169))),(True,np.zeros((20,169))),(True,np.zeros((21,168))),(True,np.full((21,169),np.nan))]:
            with self.assertRaises(ValueError):validate_rows(dict(completed=complete,rows=rows),84,.2)


if __name__=='__main__':unittest.main()
