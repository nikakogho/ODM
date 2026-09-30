from pathlib import Path
import tempfile
import unittest
from scripts import n10_completed_parent_provenance as a


class Tests(unittest.TestCase):
    def test_only_exact_archived_completed_generator_is_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);p=root/'scripts/continue_n10_service_cycle.py';p.parent.mkdir();p.write_text('new controller')
            old=next(iter(a.GENERATORS['scripts/continue_n10_service_cycle.py']))
            accepted=a.verify({'scripts/continue_n10_service_cycle.py':old},root)
            self.assertEqual(len(accepted),1);self.assertEqual(accepted[0]['parent_sha256'],old)
            self.assertEqual(accepted[0]['archived_revision'],'9704137')
            with self.assertRaises(ValueError):a.verify({'scripts/continue_n10_service_cycle.py':'0'*64},root)
    def test_physical_change_and_outside_path_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);p=root/'physics.py';p.write_text('physical model')
            digest=a.hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertEqual(a.verify({'physics.py':digest},root),[])
            with self.assertRaises(ValueError):a.verify({'physics.py':'0'*64},root)
            with self.assertRaises(ValueError):a.verify({'../physics.py':digest},root)


if __name__=='__main__':unittest.main()
