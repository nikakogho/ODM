from importlib.metadata import PackageNotFoundError
import unittest
from simulation.scripts.check_supported_environment import pins,inspect

class EnvironmentTests(unittest.TestCase):
    def test_comments_and_exact_pins(self):self.assertEqual(pins('# comment\nnumpy==2.5.2\n'),{'numpy':'2.5.2'})
    def test_unpinned_duplicate_and_empty_rejected(self):
        for raw in ('','numpy>=2','numpy==2\nnumpy==2','-r other.txt'):
            with self.assertRaises(ValueError):pins(raw)
    def test_matching(self):self.assertTrue(inspect({'a':'1'},lambda n:'1','3.14.6')['passed'])
    def test_wrong_python(self):self.assertFalse(inspect({'a':'1'},lambda n:'1','3.13.1')['passed'])
    def test_wrong_version(self):self.assertFalse(inspect({'a':'1'},lambda n:'2','3.14.6')['passed'])
    def test_missing(self):
        def lookup(n):raise PackageNotFoundError(n)
        self.assertFalse(inspect({'a':'1'},lookup,'3.14.6')['passed'])

if __name__=='__main__':unittest.main()
