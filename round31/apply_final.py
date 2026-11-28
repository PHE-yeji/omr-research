import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_physical_role_export import apply
RUN=ROOT/'round29/unseen-op55no2/first-inference';p=json.loads((ROOT/'round31/physical-plan.json').read_text());a=apply(p,ROOT/'round30/entrypoints/op55-on/page-05/source.candidate.musicxml',RUN/'baseline/page-05/source.png',RUN/'baseline/page-05/tokens.json',ROOT/'round31/op55-development.musicxml');(ROOT/'round31/export-audit-final.json').write_text(json.dumps(a,indent=2));assert [r['measure']for r in a['changes']]==[2,3,4];assert [r['restored_measured_numeric_time']for r in a['changes']]==[None,['6','4'],['6','4']];print(json.dumps({'changed':[2,3,4],'restored_measured_time':[3,4]}))
