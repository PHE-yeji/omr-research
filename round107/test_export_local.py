import json
from pathlib import Path
import tempfile
import unittest

from revise_export import export,load_fixed_views,sha

ROOT=Path(__file__).resolve().parents[1]


class ExportTests(unittest.TestCase):
    def test_actual_page_export_preserves_input_and_rewrites_only_proved_timing(self):
        previous=ROOT/'round106/full-exports38-v2/manjianghong-c/page-03/stage101/export'
        original=(previous/'candidate.musicxml').read_bytes()
        with tempfile.TemporaryDirectory()as d:
            result=export(previous,Path(d)/'new')
            self.assertEqual(len(result['source_timing_transaction']['changed_notes']),15)
            self.assertTrue(result['schema_valid']);self.assertTrue(result['import_succeeded'])
            self.assertEqual(result['missing_imported_clef_definitions'],[])
            self.assertEqual((previous/'candidate.musicxml').read_bytes(),original)
            self.assertEqual(result['combined_native_owners'],json.loads((previous/'audit.json').read_text(encoding='utf8'))['combined_native_owners'])

    def test_changed_base_candidate_is_rejected_before_source_planning(self):
        previous=ROOT/'round106/full-exports38-v2/manjianghong-c/page-03/stage101/export'
        with tempfile.TemporaryDirectory()as d:
            base=Path(d)/'base';base.mkdir()
            (base/'audit.json').write_bytes((previous/'audit.json').read_bytes())
            (base/'candidate.musicxml').write_bytes((previous/'candidate.musicxml').read_bytes()+b' ')
            with self.assertRaises(ValueError):export(base,Path(d)/'new')
            self.assertFalse((Path(d)/'new').exists())

    def test_different_geometry_pixels_are_rejected_before_planning(self):
        previous=ROOT/'round106/full-exports38-v2/manjianghong-c/page-03/stage101/export'
        with tempfile.TemporaryDirectory()as d:
            base=Path(d)/'base';base.mkdir();geometry=Path(d)/'geometry';geometry.mkdir()
            audit=json.loads((previous/'audit.json').read_text(encoding='utf8'));audit['geometry_dir']=str(geometry)
            (geometry/'geometry-audit.json').write_text(json.dumps(dict(image_sha256='0'*64)),encoding='utf8')
            (base/'audit.json').write_text(json.dumps(audit),encoding='utf8')
            (base/'candidate.musicxml').write_bytes((previous/'candidate.musicxml').read_bytes())
            with self.assertRaises(ValueError):export(base,Path(d)/'new')
            self.assertFalse((Path(d)/'new').exists())

    def test_fixed_view_token_mutation_cannot_be_used_as_corroboration(self):
        with tempfile.TemporaryDirectory()as d:
            folder=Path(d);views=[];inputs=[]
            for i,size in enumerate([1536,1504]):
                view=folder/f'view{i}';view.mkdir()
                (view/'source.png').write_bytes(b'same retained source bytes')
                (view/'layout.json').write_text('{}',encoding='utf8');(view/'source.reading.json').write_text('{"tokens":{}}',encoding='utf8')
                views.append(dict(size=size,case=str(view),source_sha256=sha(view/'source.png')))
                inputs.extend(dict(path=str(view/name),sha256=sha(view/name))for name in ['source.png','layout.json','source.reading.json'])
            manifest=folder/'views.json';manifest.write_text(json.dumps(views),encoding='utf8')
            inputs.append(dict(path=str(manifest),sha256=sha(manifest)));digest=views[0]['source_sha256']
            (folder/'fusion-audit.json').write_text(json.dumps(dict(source_sha256=digest,view_manifest=str(manifest),inputs=inputs)),encoding='utf8')
            self.assertEqual(len(load_fixed_views(folder,digest)[0]),2)
            (folder/'view1/source.reading.json').write_text('{"tokens":{"altered":true}}',encoding='utf8')
            with self.assertRaises(ValueError):load_fixed_views(folder,digest)


if __name__=='__main__':unittest.main()
