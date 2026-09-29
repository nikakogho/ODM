import json,tempfile,unittest
from pathlib import Path
from scripts import n08_seal as seal


class Tests(unittest.TestCase):
    def test_incomplete_or_duplicate_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)
            for names in ([],['sag-1']*24):
                (path/'summary.json').write_text(json.dumps(dict(cases=[dict(name=n) for n in names])))
                with self.assertRaisesRegex(ValueError,'manifest'):seal.audit_campaign(path)

    def test_changed_source_cannot_be_sealed(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root);source=path/'physics.py';source.write_text('different')
            rows=[dict(name=f'{kind}-{n}') for kind in seal.KINDS for n in (1,8,16,32)]
            (path/'summary.json').write_text(json.dumps(dict(cases=rows,sources_unchanged=True,sources={str(source):'wrong'})))
            with self.assertRaisesRegex(ValueError,'Source-frozen'):seal.audit_campaign(path)


if __name__=='__main__':unittest.main()
