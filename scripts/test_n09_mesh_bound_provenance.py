import hashlib,subprocess,unittest
from pathlib import Path
from scripts import n09_mesh_bound_provenance as p,n09_direct_package as package,n09_mesh_contract as mesh,n04_model as a


class Tests(unittest.TestCase):
    def test_only_exact_pinned_validation_changes_accepted(self):
        for path in p.REPLACEMENTS:
            original=subprocess.run(['git','show',p.REV+':'+path],cwd=p.ROOT,check=True,capture_output=True).stdout
            self.assertTrue(p.accepts(path,hashlib.sha256(original).hexdigest()))
            self.assertFalse(p.accepts(path,'0'*64))
            self.assertFalse(p.verify_text(path,original.decode(),Path(path).read_text()+'\n# unrelated\n'))
    def test_expanded_mesh_is_admitted_and_still_bounded(self):
        for c,f,n in ((64,32,100),(128,64,196)):
            config=package.reference(c,free_cells=f);model,_,_,_=a.build(config)
            self.assertEqual(model.mechanical.cells,n)
            self.assertEqual(mesh.uniform(n).cells,n)
        with self.assertRaises(ValueError):mesh.uniform(257)
        with self.assertRaises(ValueError):package.reference(256,free_cells=128)


if __name__=='__main__':unittest.main()
