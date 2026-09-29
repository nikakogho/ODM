import json,tempfile,unittest
from pathlib import Path
from dataclasses import asdict
from unittest.mock import patch
from scripts import n04_model as a,n09_direct_package as package,artifact_json
from work import n09_direct_clearance as screen,n09_direct_retrieval_campaign as campaign


class Tests(unittest.TestCase):
    def test_native_and_json_model_forms_screen_identically(self):
        c=package.reference(8);m,e,s,_=a.build(c)
        raw=dict(input=c,model=asdict(m),state=asdict(s))
        self.assertEqual(screen.inspect(raw),screen.inspect(json.loads(artifact_json.dumps(raw))))

    def test_raw_trajectory_survives_postprocess_failure(self):
        result=dict(completed=True,input={},model={},frames=[dict(q=(1.,2.))])
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'raw.json'
            with patch.object(campaign.clearance,'inspect',side_effect=ValueError('Injected reporting failure')):
                with self.assertRaises(ValueError):campaign.retain_then_screen(result,path)
            self.assertEqual(json.loads(path.read_text()),artifact_json.normalize(result))


if __name__=='__main__':unittest.main()
